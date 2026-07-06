import os
import socket

from concordia.language_model import language_model
from concordia.language_model.base_gpt_model import BaseGPTModel
from concordia.utils import measurements as measurements_lib
import openai

DEFAULT_BASE_URL = 'https://api.deepseek.com'


def _maybe_pin_dns() -> None:
  spec = os.environ.get('DEEPSEEK_RESOLVE')
  if not spec:
    return
  mapping = {}
  for pair in spec.split(','):
    pair = pair.strip()
    if ':' in pair:
      host, ip = pair.rsplit(':', 1)
      mapping[host.strip()] = ip.strip()
  if not mapping:
    return
  _orig_getaddrinfo = socket.getaddrinfo

  def _patched(host, *args, **kwargs):
    return _orig_getaddrinfo(mapping.get(host, host), *args, **kwargs)

  socket.getaddrinfo = _patched


_maybe_pin_dns()


class DeepSeekLanguageModel(BaseGPTModel):

  def __init__(
      self,
      model_name: str,
      *,
      api_key: str | None = None,
      base_url: str | None = None,
      measurements: measurements_lib.Measurements | None = None,
      channel: str = language_model.DEFAULT_STATS_CHANNEL,
  ):
    if api_key is None:
      api_key = os.environ['DEEPSEEK_API_KEY']
    if base_url is None:
      base_url = os.environ.get('DEEPSEEK_BASE_URL', DEFAULT_BASE_URL)
    self._api_key = api_key
    client = openai.OpenAI(
        api_key=api_key,
        base_url=base_url,
        max_retries=6,
        timeout=120.0,
    )
    if os.environ.get('DEEPSEEK_DISABLE_THINKING'):
      _orig_create = client.chat.completions.create

      def _create_no_thinking(*args, **kwargs):
        extra_body = dict(kwargs.get('extra_body') or {})
        extra_body.setdefault('thinking', {'type': 'disabled'})
        kwargs['extra_body'] = extra_body
        return _orig_create(*args, **kwargs)

      client.chat.completions.create = _create_no_thinking
    super().__init__(
        model_name=model_name,
        client=client,
        measurements=measurements,
        channel=channel,
    )

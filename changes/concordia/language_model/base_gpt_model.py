# Copyright 2023 DeepMind Technologies Limited.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.


from collections.abc import Collection, Sequence
from concordia.language_model import language_model
from concordia.utils import measurements as measurements_lib
from concordia.utils import sampling
from openai import AzureOpenAI, OpenAI
from typing_extensions import override

_MAX_MULTIPLE_CHOICE_ATTEMPTS = 20


class BaseGPTModel(language_model.LanguageModel):
    """Base class for GPT models (OpenAI and Azure)"""

    def __init__(
        self,
        model_name: str,
        client: AzureOpenAI | OpenAI,
        measurements: measurements_lib.Measurements | None = None,
        channel: str = language_model.DEFAULT_STATS_CHANNEL,
    ):
        """Initializes the base instance."""
        self._model_name = model_name
        self._measurements = measurements
        self._channel = channel
        self._client = client

    @override
    def sample_text(
        self,
        prompt: str,
        *,
        max_tokens: int = language_model.DEFAULT_MAX_TOKENS,
        terminators: Collection[str] = language_model.DEFAULT_TERMINATORS,
        temperature: float = language_model.DEFAULT_TEMPERATURE,
        timeout: float = language_model.DEFAULT_TIMEOUT_SECONDS,
        seed: int | None = None,
    ) -> str:
        # Limit tokens to 4000 for GPT models
        max_tokens = min(max_tokens, 4000)

        messages = [
            {'role': 'system',
             'content': ('You always continue sentences provided ' +
                         'by the user and you never repeat what ' +
                         'the user already said.')},
            {'role': 'user',
             'content': 'Question: Is Jake a turtle?\nAnswer: Jake is '},
            {'role': 'assistant',
             'content': 'not a turtle.'},
            {'role': 'user',
             'content': ('Question: What is Priya doing right now?\nAnswer: ' +
                         'Priya is currently ')},
            {'role': 'assistant',
             'content': 'sleeping.'},
            {'role': 'user',
             'content': prompt}
        ]

        response = self._client.chat.completions.create(
            model=self._model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            stop=terminators,
            seed=seed,
        )

        if self._measurements is not None:
            self._measurements.publish_datum(
                self._channel,
                {'raw_text_length': len(response.choices[0].message.content)},
            )

        import os as _os
        _log_path = _os.environ.get('DEEPSEEK_USAGE_LOG')
        if _log_path:
            try:
                import json as _json
                _u = response.usage
                _hit = getattr(_u, 'prompt_cache_hit_tokens', None)
                _miss = getattr(_u, 'prompt_cache_miss_tokens', None)
                _rec = {
                    'model': self._model_name,
                    'prompt_tokens': _u.prompt_tokens,
                    'completion_tokens': _u.completion_tokens,
                    'cache_hit_tokens': _hit,
                    'cache_miss_tokens': _miss,
                }
                with open(_log_path, 'a') as _f:
                    _f.write(_json.dumps(_rec) + '\n')
            except Exception:  # pylint: disable=broad-except
                pass
        return response.choices[0].message.content

    @override
    def sample_choice(
        self,
        prompt: str,
        responses: Sequence[str],
        *,
        seed: int | None = None,
    ) -> tuple[int, str, dict[str, float]]:
        prompt = (
            prompt
            + '\nRespond EXACTLY with one of the following strings:\n'
            + '\n'.join(responses) + '.'
        )

        sample = ''
        answer = ''
        for attempts in range(_MAX_MULTIPLE_CHOICE_ATTEMPTS):
            temperature = sampling.dynamically_adjust_temperature(
                attempts, _MAX_MULTIPLE_CHOICE_ATTEMPTS)

            sample = self.sample_text(
                prompt,
                temperature=temperature,
                seed=seed,
            )
            answer = sampling.extract_choice_response(sample)
            try:
                idx = responses.index(answer)
            except ValueError:
                idx = None
                _stripped = sample.strip()
                for _i, _r in enumerate(responses):
                    if _stripped == _r:
                        idx = _i
                        break
                if idx is None:
                    for _i, _r in enumerate(responses):
                        if _r and _r in sample:
                            idx = _i
                            break
                if idx is None:
                    continue
            if self._measurements is not None:
                self._measurements.publish_datum(
                    self._channel, {'choices_calls': attempts}
                )
            return idx, responses[idx], {}

        raise language_model.InvalidResponseError(
            (f'Too many multiple choice attempts.\nLast attempt: {sample}, ' +
             f'extracted: {answer}')
        )

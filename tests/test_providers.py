import pytest
from pathlib import Path
from passport_assistant.providers import load_openai_config

def test_provider_configuration_requires_explicit_enable_and_never_repr_key(tmp_path):
    p=tmp_path/'providers.toml';p.write_text('[openai]\napi_key="private-test-secret"\nllm_model="chosen-model"\n')
    with pytest.raises(ValueError):load_openai_config(p,allow_live=False)
    c=load_openai_config(p,allow_live=True)
    assert c.llm_model=='chosen-model' and 'private-test-secret' not in repr(c)

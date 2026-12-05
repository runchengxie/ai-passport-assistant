import pytest
from test_performance_report import tool


def model(tmp_path,info=b'wakenet9s_tts2h8v2_hello_3_0.630_0.635\n'):
    for name,content in [('_MODEL_INFO_',info),('wn9_data',b'data'),('wn9_index',b'index')]:
        (tmp_path/name).write_bytes(content)
    return tmp_path


def test_audit_reports_hashes_and_never_claims_sdk_or_runtime_compatibility(tmp_path):
    r=tool('audit_wake_model').audit(model(tmp_path),1024)
    assert r['declared_family']=='wakenet9s' and r['total_bytes']==sum(p.stat().st_size for p in tmp_path.iterdir())
    assert r['fits_byte_budget'] is True
    assert r['inference_verified'] is False and r['sdk_compatibility_verified'] is False
    assert r['license_verified'] is False
    assert len(r['files']['wn9_data']['sha256'])==64


@pytest.mark.parametrize('info',[b'wakenet9_tts_hello',b'wakenet10s_hello',b'\xff',b''])
def test_audit_rejects_other_families_or_invalid_metadata(tmp_path,info):
    with pytest.raises(ValueError):tool('audit_wake_model').audit(model(tmp_path,info),1024)


def test_audit_rejects_symlinks_missing_empty_and_overbudget(tmp_path):
    p=model(tmp_path);m=tool('audit_wake_model')
    assert m.audit(p,1)['fits_byte_budget'] is False
    (p/'wn9_index').write_bytes(b'')
    with pytest.raises(ValueError):m.audit(p,1024)
    (p/'wn9_index').unlink();(p/'wn9_index').symlink_to(p/'wn9_data')
    with pytest.raises(ValueError):m.audit(p,1024)
    (p/'wn9_index').unlink()
    with pytest.raises(ValueError):m.audit(p,1024)

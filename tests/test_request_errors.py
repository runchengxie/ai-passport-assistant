from test_standalone_terminal import ROOT, compile_run, method
from passport_assistant.error_catalog import request_message


def test_error_code_is_allowlisted_and_falls_back_without_private_content():
    from passport_assistant.error_catalog import request_code
    assert request_code('no_speech') == 'no_speech'
    assert request_code('invalid_opus') == 'invalid_opus'
    assert request_code('private-provider-diagnostic') == 'request_failed'
    assert request_code(None) == 'request_failed'
    assert request_code(['no_speech']) == 'request_failed'
    assert 'private' not in request_message('private-provider-diagnostic')


def test_embedded_error_catalog_classifies_remote_codes_and_queue_failure(tmp_path):
    compile_run(tmp_path, r'''
#include "local_terminal/request_error.h"
#include <cassert>
#include <cstring>
int main(){
 assert(RequestErrorKey("no_speech")==LocalKey::NoSpeech);
 assert(RequestErrorKey("invalid_opus")==LocalKey::CaptureInvalid);
 assert(RequestErrorKey("recording_too_short")==LocalKey::NoRecording);
 assert(RequestErrorKey("recording_timeout")==LocalKey::CaptureTimeout);
 assert(RequestErrorKey("private arbitrary text")==LocalKey::RequestFailed);
 assert(RequestErrorKey("")==LocalKey::RequestFailed);
 assert(std::strstr(LocalText(LocalKey::PlaybackBusy,false),"network")==nullptr);
 assert(std::strstr(LocalText(LocalKey::PlaybackBusy,false),"OK"));
 assert(std::strstr(LocalText(LocalKey::NoSpeech,true),"OK"));
 for(size_t i=0;i<static_cast<size_t>(LocalKey::Count);++i){
  assert(*LocalText(static_cast<LocalKey>(i),false));
  assert(*LocalText(static_cast<LocalKey>(i),true));
 }
}
''')

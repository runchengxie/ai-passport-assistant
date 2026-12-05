"""Human-facing request errors, separated from stable protocol/error codes."""

CATALOGS = {
    'en': {
        'no_speech': 'No speech detected. Press OK to try again.',
        'request_failed': 'The audio request ended. Press OK to try again.',
        'recording_too_long': 'Recording is too long. Finish within 60 seconds and press OK to submit.',
        'recording_too_short': 'No recording received. Press OK, speak, then press OK again.',
        'invalid_opus': 'The microphone audio could not be decoded. Press OK to record again.',
        'recording_timeout': 'Recording timed out. Press OK to start again; submit within 60 seconds.',
    },
    'zh-CN': {
        'no_speech': '没有检测到说话，请按 OK 重试。',
        'request_failed': '语音请求已结束，请按 OK 重试。',
        'recording_too_long': '录音过长，请在 60 秒内说完并按 OK 提交。',
        'recording_too_short': '没有收到录音，请按 OK 后说话，再按 OK 提交。',
        'invalid_opus': '无法解码麦克风音频，请按 OK 重新录音。',
        'recording_timeout': '录音已超时，请按 OK 重录，并在 60 秒内提交。',
    },
}


def request_message(code, locale='en'):
    catalog = CATALOGS.get(locale, CATALOGS['en'])
    return catalog.get(code, CATALOGS['en']['request_failed'])


def request_code(code):
    return code if isinstance(code, str) and code in CATALOGS['en'] else 'request_failed'

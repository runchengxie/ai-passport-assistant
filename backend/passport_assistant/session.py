import json
import time
import uuid
from .voices import valid_voice, valid_style
from .turn_protocol import valid_request_id, decode_audio
from .endpointing import EnergyEndpoint
from .audio import OpusCodec


class ProtocolError(ValueError):
    pass


AUDIO = {"format": "opus", "sample_rate": 16000, "channels": 1, "frame_duration": 60}


class Session:
    def __init__(self, recording_timeout=60, *, endpointing=None):
        self.id = uuid.uuid4().hex
        self.state = 'new'
        self.audio, self.history = [], []
        self.voice = self.voice_style = None
        self.locale = 'en'
        self.started = 0.0
        self.recording_timeout = recording_timeout
        self.turn_ids = False
        self.request_id = self.generation = self.trace_boot = 0
        self.endpoint_config = endpointing
        self.endpoint = self.endpoint_codec = None
        self.trace = None

    def mark_stage(self, event):
        if self.trace:
            self.trace(self.request_id if self.turn_ids else self.generation, event)

    def _close_endpoint(self):
        if self.endpoint_codec:
            self.endpoint_codec.close()
        self.endpoint = self.endpoint_codec = None

    def abort(self):
        self._close_endpoint()
        self.audio.clear()
        self.state = 'idle'

    def tagged(self, event):
        return {**event, 'request_id': self.request_id} if self.turn_ids else event

    def _submit(self, automatic=False):
        if automatic:
            self.mark_stage('submit_received')
        self._close_endpoint()
        self.state = 'processing'
        events = [self.tagged({'type':'listen','state':'stop','automatic':True})] if automatic else []
        return events + [self.tagged({'type':'_respond'})]

    def accept(self, raw):
        if isinstance(raw, bytes):
            if self.turn_ids:
                try:
                    request_id, raw = decode_audio(raw)
                except ValueError as error:
                    raise ProtocolError(str(error)) from error
                if request_id < self.request_id or (request_id == self.request_id and self.state == 'idle'):
                    return []
                if request_id != self.request_id:
                    raise ProtocolError('Unexpected audio request ID')
            if not 0 < len(raw) <= 1275:
                raise ProtocolError('Invalid audio size')
            if self.state == 'processing':
                return []
            if self.state != 'listening':
                raise ProtocolError('Unexpected audio packet')
            if len(self.audio) >= 1000 or time.monotonic() - self.started > self.recording_timeout:
                raise ProtocolError('Recording limit reached')
            if not self.audio:
                self.mark_stage('capture_first_packet')
            self.audio.append(raw)
            if self.endpoint:
                try:
                    decision = self.endpoint.feed(self.endpoint_codec.decode(raw))
                except ValueError as error:
                    raise ProtocolError('Invalid endpoint audio') from error
                if decision == 'submit':
                    self.mark_stage('endpoint_submit')
                    return self._submit(automatic=True)
                if decision == 'no_speech':
                    self.mark_stage('no_speech')
                    self.abort()
                    return [self.tagged({'type':'_no_speech'})]
            return []
        if len(raw) > 65536:
            raise ProtocolError('Message too large')
        try:
            msg = json.loads(raw)
        except (ValueError, TypeError) as error:
            raise ProtocolError('Invalid JSON') from error
        if not isinstance(msg, dict):
            raise ProtocolError('Expected object')
        kind = msg.get('type')
        if kind == 'hello':
            if (self.state != 'new' or msg.get('version') != 1 or
                    msg.get('transport') != 'websocket' or msg.get('audio_params') != AUDIO):
                raise ProtocolError('Unsupported handshake')
            features = msg.get('features', {})
            if not isinstance(features, dict) or type(features.get('turn_ids',False)) is not bool:
                raise ProtocolError('Invalid features')
            self.turn_ids = features.get('turn_ids', False)
            boot = msg.get('trace_boot', 0)
            if type(boot) is not int or not 0 <= boot <= 0xFFFFFFFF:
                raise ProtocolError('Invalid trace boot ID')
            self.trace_boot = boot
            self.state = 'idle'
            reply_features = {'mcp':False}
            if self.turn_ids:
                reply_features['turn_ids'] = True
                if self.endpoint_config:
                    reply_features['endpointing'] = 'energy-v1'
            return [{'type':'hello','version':1,'transport':'websocket','session_id':self.id,
                     'audio_params':AUDIO.copy(),'features':reply_features}]
        if self.state == 'new':
            raise ProtocolError('Handshake required')
        if self.turn_ids:
            request_id = msg.get('request_id')
            if not valid_request_id(request_id):
                raise ProtocolError('Request ID required')
            if kind == 'listen' and msg.get('state') == 'start':
                if request_id <= self.request_id:
                    raise ProtocolError('Replayed request ID')
            elif request_id < self.request_id:
                return []
            elif request_id != self.request_id:
                raise ProtocolError('Unexpected request ID')
        if kind == 'abort':
            self.mark_stage('cancel_received')
            self.abort()
            event = {'type':'tts','state':'stop','session_id':self.id}
            if self.turn_ids:
                event.update(request_id=self.request_id, cancelled=True)
            return [event]
        if kind == 'listen':
            state = msg.get('state')
            if state == 'start' and self.state == 'idle' and msg.get('mode','manual') in ('manual','auto'):
                voice, style, locale = msg.get('voice'), msg.get('voice_style'), msg.get('locale','en')
                if voice is not None and not valid_voice(voice):
                    raise ProtocolError('Unsupported voice')
                if (style is not None and not valid_style(style)) or locale not in ('en','zh-CN'):
                    raise ProtocolError('Unsupported voice style or locale')
                endpoint = msg.get('endpointing')
                if endpoint is not None and (not self.turn_ids or not self.endpoint_config or endpoint != 'energy-v1'):
                    raise ProtocolError('Endpointing not negotiated')
                if self.turn_ids:
                    self.request_id = request_id
                self.generation += 1
                self.voice, self.voice_style, self.locale = voice, style, locale
                self.audio.clear()
                self.started = time.monotonic()
                self.state = 'listening'
                if endpoint:
                    self.endpoint = EnergyEndpoint(self.endpoint_config)
                    self.endpoint_codec = OpusCodec()
                self.mark_stage('request_start')
                return []
            if state == 'stop' and self.state == 'listening':
                if time.monotonic() - self.started > self.recording_timeout:
                    self.abort()
                    raise ProtocolError('Recording expired')
                if self.endpoint and not self.endpoint.has_speech:
                    self.mark_stage('no_speech')
                    self.abort()
                    return [self.tagged({'type':'_no_speech'})]
                self.mark_stage('submit_received')
                return self._submit()
            if self.turn_ids and state == 'stop' and self.state in ('processing','idle'):
                return []  # A manual stop racing an automatic one is a single commit.
        raise ProtocolError('Invalid message or session state')

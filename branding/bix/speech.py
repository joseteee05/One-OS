"""Offline speech recognition with Vosk and the current PipeWire microphone."""

import ctypes
import json
import os
from pathlib import Path
import select
import subprocess
import time


RATE = 16000
LISTEN_SECONDS = 7
ASSETS = Path('/usr/lib/oneos/bix')


class Model:
    def __init__(self, directory=ASSETS):
        try:
            self.api = ctypes.CDLL(str(directory / 'libvosk.so'))
        except OSError as error:
            raise RuntimeError('No se pudo iniciar el reconocimiento de voz de BIX.') from error
        pointer = ctypes.c_void_p
        char = ctypes.c_char_p
        self.api.vosk_set_log_level.argtypes = [ctypes.c_int]
        self.api.vosk_set_log_level.restype = None
        self.api.vosk_model_new.argtypes = [char]
        self.api.vosk_model_new.restype = pointer
        self.api.vosk_model_free.argtypes = [pointer]
        self.api.vosk_model_free.restype = None
        self.api.vosk_recognizer_new.argtypes = [pointer, ctypes.c_float]
        self.api.vosk_recognizer_new.restype = pointer
        self.api.vosk_recognizer_new_grm.argtypes = [pointer, ctypes.c_float, char]
        self.api.vosk_recognizer_new_grm.restype = pointer
        self.api.vosk_recognizer_free.argtypes = [pointer]
        self.api.vosk_recognizer_free.restype = None
        self.api.vosk_recognizer_accept_waveform.argtypes = [pointer, char, ctypes.c_int]
        self.api.vosk_recognizer_accept_waveform.restype = ctypes.c_int
        for function in (self.api.vosk_recognizer_result, self.api.vosk_recognizer_final_result):
            function.argtypes = [pointer]
            function.restype = char

        self.api.vosk_set_log_level(-1)
        self.model = self.api.vosk_model_new(os.fsencode(directory / 'es'))
        if not self.model:
            raise RuntimeError('BIX no pudo cargar el modelo de español.')

    def close(self):
        if self.model:
            self.api.vosk_model_free(self.model)
            self.model = None

    def recognize(self, blocks, phrases=()):
        if phrases:
            grammar = json.dumps([*phrases, '[unk]'], ensure_ascii=False).encode()
            recognizer = self.api.vosk_recognizer_new_grm(self.model, RATE, grammar)
        else:
            recognizer = self.api.vosk_recognizer_new(self.model, RATE)
        if not recognizer:
            raise RuntimeError('BIX no pudo iniciar el reconocimiento.')
        try:
            for data in blocks:
                status = self.api.vosk_recognizer_accept_waveform(recognizer, data, len(data))
                if status < 0:
                    raise RuntimeError('BIX no pudo leer el audio del micrófono.')
                if status:
                    text = json.loads(self.api.vosk_recognizer_result(recognizer))['text']
                    if text:
                        return text
            return json.loads(self.api.vosk_recognizer_final_result(recognizer))['text']
        finally:
            self.api.vosk_recognizer_free(recognizer)


def listen(model, stopped, phrases):
    if stopped.is_set():
        return ''
    command = ['pw-record', '--rate', str(RATE), '--channels', '1', '--format', 's16', '-']
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError as error:
        raise RuntimeError('No se pudo abrir el micrófono con PipeWire.') from error

    def blocks():
        deadline = time.monotonic() + LISTEN_SECONDS
        received = False
        while not stopped.is_set() and time.monotonic() < deadline:
            ready, _, _ = select.select([process.stdout], [], [], .1)
            if ready:
                data = os.read(process.stdout.fileno(), 4096)
                if data:
                    received = True
                    yield data
                else:
                    if not stopped.is_set():
                        raise RuntimeError('PipeWire no pudo leer el micrófono.')
                    break
        if not received and not stopped.is_set():
            raise RuntimeError('No llegó audio. Revisa el micrófono en Ajustes.')

    try:
        return model.recognize(blocks(), phrases)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        process.stdout.close()

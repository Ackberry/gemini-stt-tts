import asyncio
import wave
import google.genai as genai
from google.genai import types
import pyaudio
import numpy as np
from dotenv import load_dotenv
import os
import subprocess

load_dotenv()
os.environ.setdefault('GOOGLE_CLOUD_PROJECT', os.getenv('GOOGLE_CLOUD_PROJECT', 'blossom25'))

client = genai.Client()
model = "gemini-2.0-flash-exp"

def find_audio_device():
    audio = pyaudio.PyAudio()
    best_device = None
    for i in range(audio.get_device_count()):
        info = audio.get_device_info_by_index(i)
        if info['maxInputChannels'] > 0:
            if best_device is None or info['maxInputChannels'] > best_device[1]:
                best_device = (i, info['maxInputChannels'])
    audio.terminate()
    return best_device[0] if best_device else None

def record_audio_with_vad(sample_rate=16000, silence_threshold=500, silence_duration=0.5):
    chunk = 1024
    format = pyaudio.paInt16
    channels = 1
    audio = pyaudio.PyAudio()
    device_index = find_audio_device()
    if device_index is None:
        return b''
    stream = audio.open(format=format, channels=channels, rate=sample_rate, input=True, input_device_index=device_index, frames_per_buffer=chunk)
    frames = []
    silence_chunks = 0
    silence_chunk_limit = int((silence_duration * sample_rate) / chunk)
    recording_started = False
    min_recording_chunks = int((0.5 * sample_rate) / chunk)
    try:
        while True:
            data = stream.read(chunk)
            frames.append(data)
            audio_data = np.frombuffer(data, dtype=np.int16)
            amplitude = np.max(np.abs(audio_data))
            if amplitude > silence_threshold:
                if not recording_started:
                    recording_started = True
                silence_chunks = 0
            else:
                if recording_started:
                    silence_chunks += 1
            if (recording_started and len(frames) >= min_recording_chunks and silence_chunks >= silence_chunk_limit):
                break
            if len(frames) > int(30 * sample_rate / chunk):
                break
    except KeyboardInterrupt:
        pass
    finally:
        stream.stop_stream()
        stream.close()
        audio.terminate()
    if not frames:
        return b''
    return b''.join(frames)

async def main():
    while True:
        try:
            print("Listening...")
            async with client.aio.live.connect(model=model) as session:
                audio_bytes = record_audio_with_vad(sample_rate=16000)
                if not audio_bytes:
                    continue
                print("Processing...")
                await session.send_realtime_input(audio=types.Blob(data=audio_bytes, mime_type="audio/pcm;rate=16000"))
                output_file = "response_audio.wav"
                wf = wave.open(output_file, 'wb')
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                response_received = False
                try:
                    async def get_response():
                        nonlocal response_received
                        async for response in session.receive():
                            if hasattr(response, 'server_content') and response.server_content and response.server_content.interrupted:
                                break
                            if response.data is not None:
                                wf.writeframes(response.data)
                                response_received = True
                            if response_received and response.data is None:
                                break
                    await asyncio.wait_for(get_response(), timeout=10.0)
                    if response_received:
                        wf.close()
                        print("Speaking...")
                        subprocess.run(['aplay', output_file], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    else:
                        wf.close()
                except asyncio.TimeoutError:
                    wf.close()
        except Exception:
            await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(main()) 
import asyncio
import os
import wave
import subprocess
import numpy as np
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv('GEMINI_API_KEY_MAIN'))
model = "gemini-2.0-flash-exp"
config = {"response_modalities": ["AUDIO"]}

def record_audio(duration=3, filename="input.wav"):
    """Record audio using arecord command"""
    try:
        # Try USB audio first
        cmd = [
            'arecord', '-D', 'plughw:1,0', '-f', 'S16_LE', '-r', '16000', 
            '-c', '1', '-t', 'wav', '-d', str(duration), filename
        ]
        result = subprocess.run(cmd, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        
        if result.returncode != 0:
            # Fallback to default device
            cmd = [
                'arecord', '-f', 'S16_LE', '-r', '16000', 
                '-c', '1', '-t', 'wav', '-d', str(duration), filename
            ]
            subprocess.run(cmd, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL, check=True)
        
    except Exception as e:
        print(f"Recording failed: {e}")
        return None
    
    try:
        # Read the recorded file and get audio level
        with wave.open(filename, 'rb') as wf:
            frames = wf.readframes(wf.getnframes())
            audio_array = np.frombuffer(frames, dtype=np.int16)
            print(f"Audio level: {np.max(np.abs(audio_array))}")
        
        return frames
    except Exception as e:
        print(f"Error reading audio: {e}")
        return None

def play_audio(filename):
    """Try multiple audio playback methods"""
    methods = [
        ['paplay', filename],
        ['aplay', '-D', 'plughw:0,0', filename],
        ['aplay', filename],
        ['omxplayer', '--no-keys', filename]
    ]
    
    for method in methods:
        try:
            subprocess.run(method, check=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            return
        except:
            continue
    
    print("Audio playback failed")

async def process_audio(audio_bytes):
    """Process single audio request with fresh session"""
    try:
        async with client.aio.live.connect(model=model, config=config) as session:
            # Send audio
            await session.send_realtime_input(
                audio=types.Blob(data=audio_bytes, mime_type="audio/pcm")
            )
            
            # Create output file
            wf = wave.open("response.wav", "wb")
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            
            response_received = False
            timeout_count = 0
            
            async for response in session.receive():
                if response.data:
                    wf.writeframes(response.data)
                    response_received = True
                    print("Got audio response")
                
                if response.server_content and response.server_content.interrupted:
                    break
                    
                # Add timeout to avoid hanging
                timeout_count += 1
                if timeout_count > 50:  # Reasonable limit
                    break
            
            wf.close()
            
            if response_received:
                play_audio('response.wav')
                return True
            else:
                print("No audio response received")
                return False
                
    except Exception as e:
        print(f"API Error: {e}")
        return False

async def main():
    while True:
        try:
            print("Recording 3s...")
            audio_bytes = record_audio()
            
            if audio_bytes is None:
                print("Recording failed, retrying...")
                await asyncio.sleep(2)
                continue
            
            print("Processing with Gemini...")
            try:
                success = await asyncio.wait_for(process_audio(audio_bytes), timeout=15)
            except asyncio.TimeoutError:
                print("process_audio timed out")
                success = False
            
            if not success:
                print("Request failed, retrying...")
                await asyncio.sleep(2)
            else:
                await asyncio.sleep(1)
            
        except KeyboardInterrupt:
            print("Stopping...")
            break
        except Exception as e:
            print(f"Error: {e}")
            await asyncio.sleep(3)

if __name__ == "__main__":
    asyncio.run(main()) 
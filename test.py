# Test file: https://storage.googleapis.com/generativeai-downloads/data/16000.wav
# Install helpers for converting files: pip install librosa soundfile
import asyncio
import io
import os
import wave
from google import genai
from google.genai import types
import soundfile as sf
import librosa
import pyaudio
import numpy as np
from dotenv import load_dotenv

load_dotenv()

# Get API key from env file
api_key = os.getenv('GEMINI_API_KEY_MAIN')
if not api_key:
    raise ValueError("GEMINI_API_KEY_MAIN not found in .env file")

client = genai.Client(api_key=api_key)

# Use the native audio output model
model = "gemini-2.0-flash-exp"

config = {
    "response_modalities": ["AUDIO"],
    "system_instruction": "You are a helpful assistant and answer in a friendly tone.",
}

def record_audio(duration=3, sample_rate=16000):
    """Record audio from microphone"""
    chunk = 1024
    format = pyaudio.paInt16
    channels = 1
    
    audio = pyaudio.PyAudio()
    
    print(f"Recording for {duration} seconds... Speak now!")
    
    stream = audio.open(format=format,
                       channels=channels,
                       rate=sample_rate,
                       input=True,
                       frames_per_buffer=chunk)
    
    frames = []
    for i in range(0, int(sample_rate / chunk * duration)):
        data = stream.read(chunk)
        frames.append(data)
    
    print("Recording finished!")
    
    stream.stop_stream()
    stream.close()
    audio.terminate()
    
    # Check if we recorded actual audio
    audio_bytes = b''.join(frames)
    audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
    max_amplitude = np.max(np.abs(audio_array))
    print(f"Max audio amplitude: {max_amplitude} (should be > 1000 for speech)")
    
    if max_amplitude < 100:
        print("Warning: Very quiet audio detected. Check your microphone!")
    
    return audio_bytes

async def main():
    print("Gemini Live Audio Chat - Audio Only")
    print("Audio recording will start automatically...")
    print("(Close the terminal window to quit)")
    
    while True:
        session = None
        try:
            print("Creating new session...")
            # Create a fresh session for each interaction
            async with client.aio.live.connect(model=model, config=config) as session:
                print("\n--- New Conversation ---")
                print("Getting ready to record...")
                
                # Record actual audio from microphone
                audio_bytes = record_audio(duration=3)
                
                print(f"Audio data size: {len(audio_bytes)} bytes")
                print("Sending audio to Gemini...")
                
                # Send audio with proper PCM format specification
                await session.send_realtime_input(
                    audio=types.Blob(
                        data=audio_bytes, 
                        mime_type="audio/pcm;rate=16000"
                    )
                )
                
                # Create output audio file
                output_file = "response_audio.wav"
                wf = None
                response_received = False
                
                try:
                    wf = wave.open(output_file, "wb")
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)  # Output is 24kHz
                    
                    print("Getting response...")
                    
                    # Process responses with timeout
                    response_count = 0
                    timeout_seconds = 15
                    
                    try:
                        # Use asyncio.wait_for to add timeout to the entire receive loop
                        async def process_responses():
                            nonlocal response_count, response_received, wf
                            async for response in session.receive():
                                response_count += 1
                                print(f"Response #{response_count}: {type(response)}")
                                
                                if hasattr(response, 'server_content') and response.server_content:
                                    print(f"Server content: {response.server_content}")
                                    if response.server_content.interrupted:
                                        print("Response interrupted")
                                        break
                                
                                if response.data is not None:
                                    print(f"Writing {len(response.data)} bytes of audio data")
                                    wf.writeframes(response.data)
                                    response_received = True
                                
                                # Check for end of response (when we get a response without data)
                                if response_received and response.data is None:
                                    print("End of response detected")
                                    break
                                    
                                # Safety limit to prevent infinite loops
                                if response_count > 100:
                                    print("Too many responses, breaking...")
                                    break
                        
                        await asyncio.wait_for(process_responses(), timeout=timeout_seconds)
                        
                    except asyncio.TimeoutError:
                        print(f"Response timeout after {timeout_seconds} seconds - no response received")
                    except Exception as e:
                        print(f"Error during response reception: {e}")
                        import traceback
                        traceback.print_exc()
                            
                except Exception as e:
                    print(f"Error during response processing: {e}")
                    import traceback
                    traceback.print_exc()
                finally:
                    if wf:
                        wf.close()
                
                if response_received:
                    print(f"Audio response saved to {output_file}")
                    print("Playing audio...")
                    # Play the audio file (Windows compatible)
                    import subprocess
                    import sys
                    try:
                        if sys.platform == "win32":
                            import os
                            os.startfile(output_file)
                        else:
                            subprocess.run(['aplay', output_file], check=True)
                    except Exception as e:
                        print(f"Could not play audio automatically: {e}")
                        print(f"Manually play: {output_file}")
                else:
                    print("No audio response received")
            
            # Wait before next recording
            print("Waiting 3 seconds before next recording...")
            import time
            time.sleep(3)
            
        except Exception as e:
            print(f"Error: {e}")
            print("Make sure you have the correct API key and model access")
            print("Waiting 5 seconds before retrying...")
            import time
            time.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
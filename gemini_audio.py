import os
import asyncio
import subprocess
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

class GeminiAudioChat:
    def __init__(self):
        self.api_key = os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in .env file")
        
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    async def get_gemini_response(self, text):
        response = await asyncio.to_thread(self.model.generate_content, text)
        return response.text

    def text_to_speech(self, text):
        subprocess.run(['espeak', text])

    async def process_interaction(self):
        print("Gemini Audio Chat")
        print("Type your message, 'q' to quit")
        
        while True:
            text_input = input("Enter your message: ").strip()
            
            if text_input.lower() == 'q':
                break
                
            if text_input:
                print("Getting response...")
                response = await self.get_gemini_response(text_input)
                print(f"Gemini: {response}")
                self.text_to_speech(response)

async def main():
    chat = GeminiAudioChat()
    await chat.process_interaction()

if __name__ == "__main__":
    asyncio.run(main()) 
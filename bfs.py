import threading
from pathlib import Path
import pyttsx3
import speech_recognition as sr
from random import randint as r
import ollama
import time

answers = {
    "option 1": "1", "option 2": "2", "option 3": "3", "option 4": "4",
    "option one": "1", "option two": "2", "option three": "3", "option four": "4"
}

downloads = Path.home() / "Downloads"

# --- Text to speech ---
def speak(text):
    engine = pyttsx3.init()
    engine.setProperty('rate', 190)  # faster speaking rate
    voices = engine.getProperty('voices')
    engine.setProperty('voice', voices[1].id)
    engine.say(text)
    engine.runAndWait()
    engine.stop()

# --- Speech recognition ---
def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        r.adjust_for_ambient_noise(source, duration=0.1)
        speak("Listening... speak now")
        try:
            audio = r.listen(source, timeout=3, phrase_time_limit=3)
            speak("Processing your answer...")
            text = r.recognize_google(audio, language='en-IN')
            print(f"You said: {text}")
            return text.lower()
        except Exception:
            speak("I didn’t catch that.")
            return None

# --- Ollama question generator ---
def generate_quiz(Class, subject, num_questions=10):
    """
    Generates exactly num_questions * 6 lines of quiz content.
    Each retry regenerates the quiz if line count is incorrect.
    """
    global data
    data = []
    expected_lines = num_questions * 6
    max_retries = 5
    tries = 0

    prompt = f"""
You are a school quiz generator AI.
Generate exactly {num_questions} multiple-choice questions for a student of Class {Class} (Grade {Class}) in the subject {subject}.

The questions must be strictly based on the standard syllabus for that grade level.
Keep the language simple and concepts appropriate for the age group.

Follow these strict rules:
1. Difficulty must match Class {Class} level. 
   - For Class 1–5 → basic, simple, everyday examples.
   - For Class 6–8 → moderate, conceptual, short reasoning.
   - For Class 9–12 → board exam level, short reasoning.
2. Each question must have 4 options and one correct answer.
3. Follow this strict format (no blank lines, no explanation):

Example:
Question 1: What is the capital of France?
1) Berlin
2) Madrid
3) Paris
4) Rome
Answer: Option 3: Paris

Rules:
- No blank lines or extra text.
- Each question set = 6 lines.
- Answer line starts with 'Answer:'.
- Output exactly {num_questions * 6} lines total.
- Do NOT add explanations, hints, or introductions.
"""


    while tries < max_retries:
        print(f"🔁 Attempt {tries + 1}: Generating quiz...")

        try:
            response = ollama.chat(
                model="llama3.2:1b-instruct-q4_0",
                messages=[{"role": "user", "content": prompt}],
                options={"num_predict": 8192}
            )

            lines = [line.strip() for line in response["message"]["content"].split("\n") if line.strip()]
            # Remove unwanted words (AI chatter)
            lines = [line for line in lines if not line.lower().startswith(("here", "sure", "example", "quiz", "okay", "note"))]
            data = lines

            if len(data) == expected_lines:
                print(f"✅ Generated {len(data)//6} questions successfully.")
                return data
            else:
                print(f"⚠️ Got {len(data)} lines, expected {expected_lines}. Retrying...")
                tries += 1
                time.sleep(10)

        except Exception as e:
            print(f"❌ Error on attempt {tries + 1}: {e}")
            tries += 1
            time.sleep(2)

    print("❌ Failed to generate correct number of lines after multiple attempts.")
    return lines
# --- Write questions to file ---
def write_questions_to_file(lines, filename):
    if not lines:
        print("⚠️ No questions to save.")
        return
    with open(filename, 'w', encoding='utf-8') as f:
        for line in lines:
            f.write(line + '\n')
    print(f"✅ Saved {len(lines)//2} questions to {filename}")

# --- Class1 ---
sub = " "
filename = ""

def Class1():
    global sub, filename
    score = 0
    slno = r(1, 5)

    if slno == 1:
        sub = "maths"; filename = "testfile.txt"
    elif slno == 2:
        sub = "science"; filename = "testfile.txt"
    elif slno == 3:
        sub = "english"; filename = "testfile.txt"
    elif slno == 4:
        sub = "gk"; filename = "testfile.txt"
    else:
        sub = "computer_science"; filename = "testfile.txt"

    speak(f"Your exam subject is {sub}")

    downloads_path = downloads / filename
    if not downloads_path.exists():
        speak(f"⚠️ File {filename} not found in Downloads.")
        return

    with open(downloads_path, "r", encoding="utf-8") as ob1:
        data = ob1.readlines()

    for line in data:
                        if line.lower().startswith("answer:"):
                            correct_answer_text = line.split(":", 1)[1].strip().lower()
                            speak("What is your answer?")
                            ans = listen()
                            if ans is None:
                                speak("No response detected.")
                                continue
                            ans_num = answers.get(ans, None)
                            if ans_num is None:
                                speak("Invalid option. Try to say option 1, option a, etc.")
                                continue

                            if correct_answer_text in ans or ans in correct_answer_text:
                                speak("Correct answer!")
                                score += 1
                            else:
                                speak(f" Incorrect. The correct answer was {correct_answer_text}.")
                        else:
                            speak(line) 

    print(f"✅ Quiz completed. Score: {score}")
    return score, sub, filename

# --- Run in parallel ---
def run_parallel():
    results = {}

    def task1():
        results["score_data"] = Class1()

    def task2():
        # Generate in background while Class1 runs
        results["questions"] = generate_quiz(1, sub, 10)

    t1 = threading.Thread(target=task1, daemon=True)
    t2 = threading.Thread(target=task2, daemon=True)

    t1.start()
    t2.start()
    t1.join()
    t2.join()

    print("✅ Both tasks completed.")
    return results

# --- Main ---
if __name__ == "__main__":
    res = run_parallel()
    if "questions" in res and res["questions"]:
        out_file = downloads / f"next_quiz_{sub}.txt"
        write_questions_to_file(res["questions"], out_file)
        print(f" Next quiz generated: {out_file}")

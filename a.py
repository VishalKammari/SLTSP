import pyttsx3

engine = pyttsx3.init('sapi5')
voices = engine.getProperty('voices')

for v in voices:
    print(v.id)
    engine.setProperty('voice', v.id)
    engine.say("Testing voice")
    engine.runAndWait()

engine.stop()

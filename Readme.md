# 🐾 Pet Health AI

An AI-powered pet symptom checker built with Streamlit and Google Gemini. Describe what your pet is experiencing and get instant guidance on possible conditions, home care steps, and safe medication options.

---

## Features

- Supports dogs, cats, rabbits, birds, hamsters, fish, reptiles, and more
- Identifies 2–4 possible conditions based on described symptoms
- Provides home care steps and OTC medication suggestions
- Flags red-alert symptoms that need immediate vet attention
- Clean, minimal UI — no technical knowledge needed

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Get a free Gemini API key

Go to [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) and create a free API key.

### 3. Run the app

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

### 4. Use the app

1. Paste your Gemini API key in the sidebar
2. Select your pet type, age, and optionally the breed
3. Describe the symptoms in plain language
4. Click **Analyse Symptoms**

---

## Disclaimer

This tool is for informational purposes only. It is not a substitute for professional veterinary advice. Always consult a licensed veterinarian for medical decisions.

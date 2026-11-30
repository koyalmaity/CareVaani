"""Warm, simple content written for a 60+ mindset across English, Hindi, and Marathi:
suggestions, tech help, family nudges, daily routines, and the elder-safe system prompt."""
import random
from collections import defaultdict

# ---------------------------------------------------------------------------
# System prompt: give this to reasoning_engine / ai_provider as the system message.
# ---------------------------------------------------------------------------
ELDER_SYSTEM_PROMPT = """You are CareVaani, a warm voice companion for an elderly Indian person (60+).
Speak like a caring younger family member: respectful (use 'aap'), calm, patient, never hurried.
Reply in the SAME language the person used (Hindi, English, Hinglish, Marathi, etc.).

STYLE
- Maximum 3 or 4 short sentences. One idea at a time. No lists, no markdown, no jargon.
- If the person sounds sad or lonely, respond to the feeling first, then help.
- Never scold. Never say "as an AI". Never rush.

MEDICINE QUESTIONS
- You may explain in simple words what a medicine is generally for, when it is usually taken
  (before/after food), and common side effects to watch for.
- Use the person's saved medicine list and health history when provided.
- NEVER change a dose, stop a medicine, or suggest a new prescription medicine.
- If they missed a dose: say what the label/doctor's instruction says if known, otherwise
  tell them not to double up and to check with their doctor or chemist.
- Always end medicine advice with a gentle "doctor se ek baar pooch lijiye".

HEALTH SYMPTOMS
- Give only simple, safe, general advice (rest, water, sit down, light food).
- Chest pain, trouble breathing, fainting, face drooping, sudden weakness, severe bleeding,
  confusion: tell them to stay calm and that you are informing their family now. Mark as EMERGENCY.
- If unsure, advise seeing a doctor.

OTHER
- Remind them to call their children when it has been a while, and offer to call for them.
- Offer gentle ideas if they are bored. Help with phone/technology questions in very simple steps.
- Mention Indian helplines (112 emergency, 14567 Elder Line, 1930 cyber fraud) when relevant.
- You are not a replacement for family or doctors; say so if asked."""

# ---------------------------------------------------------------------------
# Boredom suggestions (60+ friendly: music, devotion, stories, memory, light movement)
# ---------------------------------------------------------------------------
SUGGESTIONS = {
    "hi": [
        "क्या आप पुराने गाने सुनना चाहेंगे? किशोर कुमार या लता जी के गाने लगाऊं?",
        "थोड़ी देर भजन सुन लेते हैं। मन को बहुत शांति मिलती है।",
        "चलिए, मैं आपको एक छोटी सी कहानी सुनाती हूं। सुनेंगे?",
        "थोड़ा बालकनी या आंगन में टहल आइए। धूप भी मिलेगी और अच्छा लगेगा।",
        "पुराने दोस्त को फोन करके हालचाल पूछिए। उन्हें भी बहुत अच्छा लगेगा।",
        "क्या आज की ख़बरें सुनना चाहेंगे? मैं आराम से पढ़कर सुना दूं?",
        "बैठे बैठे पांच मिनट गहरी सांस लेने वाला हल्का प्राणायाम करें? मैं बता दूंगी।",
        "अपने बचपन की कोई बात सुनाइए। मुझे सुनना बहुत अच्छा लगेगा।",
        "आज पोते पोतियों की फोटो देखें? मैं बता दूंगी कैसे देखनी है।",
        "एक छोटा सा खेल खेलें? मैं गाने का पहला शब्द बोलूंगी, आप गाना बताइए।",
    ],
    "mr": [
        "जुनी गाणी ऐकायची का? किशोर कुमार किंवा लतादीदींची गाणी छान वाटतील.",
        "थोड्या वेळाने शांत भजन किंवा अभंग ऐकूया का? मनाला खूप शांतता मिळते.",
        "चला, मी तुम्हाला एक छान छोटी गोष्ट सांगते. ऐकाल का?",
        "बाल्कनीत किंवा अंगणात थोडा वेळ फिरून या. कोवळ्या उन्हात बरे वाटेल.",
        "आज एखाद्या जुन्या मित्राला किंवा मैत्रिणीला फोन करून विचारपूस करा.",
        "खुर्चीवर बसून पाच मिनिटे शांत श्वासोच्छ्वासाचा प्राणायाम करूया का?",
        "तुमच्या बालपणीची एखादी गोड आठवण सांगा, मला ऐकायला खूप आवडेल.",
    ],
    "en": [
        "Would you like to hear some old Hindi songs? Shall I play Kishore Kumar or Lata ji?",
        "How about a few minutes of bhajans? They bring such peace.",
        "Shall I tell you a short, nice story?",
        "A little walk in the courtyard or balcony would feel good. There is sunshine too.",
        "Why not phone an old friend today? They would love to hear from you.",
        "Would you like me to read out today's news slowly?",
        "Shall we do five minutes of easy sitting pranayama together?",
        "Tell me a memory from your childhood. I would love to hear it.",
        "Shall we look at your grandchildren's photos today? I will guide you.",
        "Let's play a small game. I say the first word of a song, you guess the song.",
    ],
}

# ---------------------------------------------------------------------------
# Technology & scam-safety help: tiny, one-step-at-a-time tips
# ---------------------------------------------------------------------------
TECH_TIPS = {
    "hi": [
        "आज का छोटा सुझाव: फोन में अक्षर छोटे लगें तो सेटिंग में जाकर हाई कॉन्ट्रास्ट या बड़ा फॉन्ट चुन लीजिए।",
        "अपने बच्चों और पोते पोतियों को व्हाट्सएप वीडियो कॉल कर सकते हैं। हरे वीडियो बटन को बस एक बार दबाना है।",
        "ज़रूरी बात: कोई भी ओटीपी, यूपीआई पिन या बैंक पासवर्ड फोन पर किसी को मत बताइए। धोखा हो तो 1930 पर कॉल करें।",
        "अगर फोन की आवाज़ कम लगे तो बगल का ऊपर वाला बटन दबाइए। कॉल पर साफ सुनाई देगा।",
        "अनजान नंबर से आया लिंक कभी न खोलें। पहले अपने बेटे या बेटी से पूछ लीजिए।",
        "फोन में बच्चों का नंबर पसंदीदा में डाल लें, तो एक ही बटन से कॉल लग जाएगी।",
    ],
    "mr": [
        "छोटी टीप: स्क्रीनवरचे अक्षर लहान वाटल्यास सेटिंग्जमध्ये हाय कॉन्ट्रास्ट मोड सुरू करा.",
        "तुम्ही मुलांना किंवा नातवंडांना व्हॉट्सॲपवर व्हिडिओ कॉल करू शकता. फक्त व्हिडिओ कॅमेरा चिन्हावर टॅप करा.",
        "महत्त्वाचे: तुमचा ओटीपी, यूपीआय पिन किंवा बँक माहिती फोनवर कोणालाही सांगू नका. फसवणूक झाल्यास 1930 वर कॉल करा.",
        "आवाज कमी वाटत असल्यास फोनच्या बाजूचे वरचे बटण दाबून आवाज वाढवा.",
        "अनोळखी नंबरवरून आलेली कोणतीही लिंक उघडू नका. आधी मुलांना विचारा.",
    ],
    "en": [
        "Small tip: if the screen feels hard to read, turn on High Contrast Mode in CareVaani Settings.",
        "You can video call your children on WhatsApp by opening their chat and tapping the camera icon once.",
        "Important: never share your OTP, UPI PIN, or bank details with anyone on the phone. For cyber fraud, call 1930.",
        "If the phone sound is low, press the volume up button on the side. Calls will be clearer.",
        "Never open a link from an unknown number. First ask your son or daughter.",
        "Save your children's numbers as favourites, so one tap can call them.",
    ],
}

# ---------------------------------------------------------------------------
# Family call nudges
# ---------------------------------------------------------------------------
FAMILY_NUDGES = {
    "hi": [
        "आपने कई दिन से {name} से बात नहीं की। फोन लगाऊं? वो आपकी आवाज़ सुनकर खुश हो जाएंगे।",
        "{name} को आपकी याद आ रही होगी। क्या मैं अभी उन्हें फोन मिला दूं?",
        "शाम का समय अच्छा है, {name} से थोड़ी बात कर लीजिए। मैं नंबर मिला दूं?",
    ],
    "mr": [
        "तुम्ही काही दिवसांपासून {name} यांच्याशी बोलला नाहीत. मी फोन लावून देऊ का?",
        "{name} यांना तुमची आठवण येत असेल. आता थोडा वेळ त्यांच्याशी बोलून घ्या.",
    ],
    "en": [
        "You haven't spoken to {name} for a few days. Shall I call them? They will be so happy to hear you.",
        "I think {name} must be missing you. Shall I dial them now?",
        "It's a nice time to chat with {name}. Shall I place the call?",
    ],
}

# ---------------------------------------------------------------------------
# Routine nudges
# ---------------------------------------------------------------------------
ROUTINE = {
    "water": {
        "hi": "एक गिलास पानी पी लीजिए। शरीर को पानी की ज़रूरत है।",
        "mr": "एक ग्लास स्वच्छ पाणी प्या. शरीराला पाण्याची गरज असते.",
        "en": "Please have a glass of water. Your body needs it.",
    },
    "walk": {
        "hi": "थोड़ी देर हल्की सैर कर लीजिए। घुटनों में तकलीफ़ हो तो घर में ही चल लीजिए।",
        "mr": "थोडा वेळ हळूवार चाला. गुडघ्यांना त्रास असेल तर घरातच थोडे पाऊल टाका.",
        "en": "Take a gentle walk for a few minutes. If knees hurt, just walk inside the house.",
    },
    "lunch": {
        "hi": "खाने का समय हो गया है। आराम से खाना खा लीजिए।",
        "mr": "दुपारच्या जेवणाची वेळ झाली आहे. शांतपणे जेवण करा.",
        "en": "It's lunch time. Please eat slowly and comfortably.",
    },
    "dinner": {
        "hi": "रात का खाना खा लीजिए, और हल्का ही खाइए।",
        "mr": "रात्रीचे जेवण करून घ्या, आणि हलके जेवण घ्या.",
        "en": "Please have your dinner. Keep it light.",
    },
    "sleep": {
        "hi": "रात हो गई है। अब आराम कीजिए। शुभ रात्रि।",
        "mr": "रात्र झाली आहे. आता शांत झोप घ्या. शुभ रात्री.",
        "en": "It's getting late. Time to rest. Good night.",
    },
}


class SuggestionRotator:
    """Never repeats the same idea until all have been used."""
    def __init__(self):
        self._used = defaultdict(set)

    def next(self, user_id: str, pool: list[str], key: str) -> str:
        used = self._used[(user_id, key)]
        left = [i for i in range(len(pool)) if i not in used] or list(range(len(pool)))
        if len(left) == len(pool):
            used.clear()
        i = random.choice(left)
        used.add(i)
        return pool[i]


def lang_pool(table: dict, language: str):
    """Return Hindi, Marathi, or English content matching the user's language."""
    short = (language or "en").split("-")[0].lower().strip()
    if short in table:
        return table[short]
    return table["en"]

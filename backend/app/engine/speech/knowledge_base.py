"""Structured Elderly Care Knowledge Base for CareVaani (English, Hindi, Marathi).

Covers safe daily senior guidance, Indian helplines, missed-dose safety,
chronic care lifestyle habits (BP/diabetes/sleep/hydration/joints), digital
scam awareness, and CareVaani usage help — strictly non-diagnostic and never
prescribing or modifying medicine dosages.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class KnowledgeEntry:
    topic: str
    patterns: tuple[str, ...]
    responses: dict[str, str]
    requires_disclaimer: bool = False


CAREVAANI_KNOWLEDGE_BASE: tuple[KnowledgeEntry, ...] = (
    KnowledgeEntry(
        topic="helplines_india",
        patterns=(
            r"\b(helpline|112|14567|108|1930|police|ambulance|elder\s*line)\b",
            r"(हेल्पलाइन|एम्बुलेंस|पुलिस|मदद नंबर|वरिष्ठ नागरिक)",
            r"(मदत क्रमांक|रुग्णवाहिका|पोलीस|ज्येष्ठ नागरिक)",
        ),
        responses={
            "en": (
                "For any medical, police, or fire emergency in India, call 112. "
                "For ambulance service call 108, for Elder Line senior support call 14567, "
                "and for online or phone fraud call 1930."
            ),
            "hi": (
                "भारत में किसी भी आपात स्थिति में 112 पर कॉल करें। "
                "एम्बुलेंस के लिए 108, वरिष्ठ नागरिक सहायता एल्डर लाइन के लिए 14567, "
                "और साइबर या फोन धोखाधड़ी के लिए 1930 पर कॉल करें।"
            ),
            "mr": (
                "भारतात कोणत्याही आणीबाणीसाठी 112 वर कॉल करा. "
                "रुग्णवाहिकेसाठी 108, ज्येष्ठ नागरिक एल्डर लाइनसाठी 14567, "
                "आणि ऑनलाइन किंवा फोन फसवणुकीसाठी 1930 वर संपर्क साधा."
            ),
        },
    ),
    KnowledgeEntry(
        topic="missed_dose_safety",
        patterns=(
            r"(missed\s*(a\s*)?(dose|medicine|pill|tablet)|forgot\s*(my\s*)?(medicine|pill|tablet|dose)|double\s*dose)",
            r"(दवा भूल|गोली भूल|दवाई छूट|डोज़ छूट|दो गोली|डबल डोज)",
            r"(औषध विसर|गोळी विसर|दोन गोळ्या)",
        ),
        responses={
            "en": (
                "If you missed a dose, do not take two doses together to catch up. "
                "Check your doctor's written label or call your doctor or chemist before taking it."
            ),
            "hi": (
                "अगर आप दवा लेना भूल गए हैं, तो कभी भी दो खुराक एक साथ न लें। "
                "कृपया पर्चे की सलाह देखें और अपने डॉक्टर या केमिस्ट से एक बार पूछ लीजिए।"
            ),
            "mr": (
                "जर तुम्ही औषध घ्यायला विसरला असाल, तर कधीही दोन डोस एकत्र घेऊ नका. "
                "कृपया डॉक्टरांचे प्रिस्क्रिप्शन पहा किंवा डॉक्टर किंवा केमिस्टला विचारून घ्या."
            ),
        },
        requires_disclaimer=True,
    ),
    KnowledgeEntry(
        topic="blood_pressure_care",
        patterns=(
            r"\b(bp|blood\s*pressure|hypertension)\b(?!.*(yaad|remind|add|set))",
            r"(ब्लड प्रेशर|बीपी बढ़|बीपी कम|उच्च रक्तचाप)",
            r"(रक्तदाब|बीपी वाढ|बीपी कमी)",
        ),
        responses={
            "en": (
                "Keep checking your blood pressure regularly and write the reading down for your doctor. "
                "Eat light home food with less salt, stay calm, and never change your BP tablet dose yourself. "
                "Please check with your doctor if you feel dizzy or unwell."
            ),
            "hi": (
                "अपना ब्लड प्रेशर नियमित रूप से जांचें और रीडिंग लिखकर रखें। "
                "कम नमक वाला हल्का घर का खाना खाएं और बिना पूछे अपनी बीपी की दवा की खुराक न बदलें। "
                "यदि चक्कर या बेचैनी हो तो डॉक्टर से एक बार पूछ लीजिए।"
            ),
            "mr": (
                "तुमचा रक्तदाब नियमित तपासा आणि नोंदी डॉक्टरांसाठी लिहून ठेवा. "
                "कमी मिठाचे हलके घरगुती जेवण घ्या आणि डॉक्टरांच्या सल्ल्याशिवाय गोळीचा डोस बदलू नका. "
                "चक्कर किंवा अस्वस्थ वाटल्यास डॉक्टरांशी संपर्क साधा."
            ),
        },
        requires_disclaimer=True,
    ),
    KnowledgeEntry(
        topic="diabetes_sugar_care",
        patterns=(
            r"\b(sugar|diabetes|glucose|insulin)\b(?!.*(yaad|remind|add|set))",
            r"(शुगर|डायबिटीज|मधुमेह|इंसुलिन)",
            r"(साखर|मधुमेह)",
        ),
        responses={
            "en": (
                "Eat small, balanced meals on time, drink water, and take gentle walks as advised by your doctor. "
                "If you feel sudden sweating, shaking, or weakness, sit down right away and check your sugar or call your doctor."
            ),
            "hi": (
                "समय पर संतुलित और हल्का भोजन करें, पानी पिएं और डॉक्टर की सलाह अनुसार हल्की सैर करें। "
                "अगर अचानक पसीना, कंपकंपी या कमजोरी लगे तो तुरंत बैठ जाएं, शुगर जांचें और डॉक्टर से बात करें।"
            ),
            "mr": (
                "वेळेवर संतुलित आणि हलका आहार घ्या, पाणी प्या आणि डॉक्टरांच्या सल्ल्याने हलके चाला. "
                "अचानक घाम येणे, थरथर किंवा अशक्तपणा जाणवल्यास लगेच बसा आणि डॉक्टरांशी संपर्क साधा."
            ),
        },
        requires_disclaimer=True,
    ),
    KnowledgeEntry(
        topic="sleep_and_rest",
        patterns=(
            r"(can't sleep|cannot sleep|trouble sleeping|insomnia|sleep\s*better|neend nahi|नींद नहीं|झोप येत नाही)",
        ),
        responses={
            "en": (
                "Keep dinner light and at least two hours before bedtime, and dim bright phone screens at night. "
                "Slow deep breaths or soft bhajans can help your mind relax. Please ask your doctor if poor sleep continues."
            ),
            "hi": (
                "रात का खाना हल्का रखें और सोने से कम से कम दो घंटे पहले खा लें। "
                "सोने से पहले फोन की तेज रोशनी से बचें और धीमी गहरी सांस लें। लगातार नींद न आए तो डॉक्टर से सलाह लें।"
            ),
            "mr": (
                "रात्रीचे जेवण हलके ठेवा आणि झोपण्यापूर्वी किमान दोन तास आधी जेवा. "
                "झोपताना मोबाईलचा तेज प्रकाश टाळा आणि शांत श्वसन करा. झोप सतत येत नसल्यास डॉक्टरांना विचारा."
            ),
        },
        requires_disclaimer=True,
    ),
    KnowledgeEntry(
        topic="hydration_heat_care",
        patterns=(
            r"(thirsty|dehydrated|drink water|summer heat|garmi|पानी पी|प्यास|धूप|उन्हाळा)",
        ),
        responses={
            "en": (
                "Sip clean water steadily through the day unless your doctor has given a fluid limit. "
                "Avoid stepping out in strong afternoon sun and wear light cotton clothes."
            ),
            "hi": (
                "दिन भर थोड़ा-थोड़ा स्वच्छ पानी पीते रहें, जब तक डॉक्टर ने पानी की सीमा न बताई हो। "
                "दोपहर की तेज धूप में बाहर जाने से बचें और हल्के सूती कपड़े पहनें।"
            ),
            "mr": (
                "डॉक्टरांनी पाण्यावर मर्यादा सांगितली नसेल तर दिवसभर थोडे थोडे स्वच्छ पाणी पीत राहा. "
                "दुपारच्या कडक उन्हात बाहेर जाणे टाळा आणि हलके सुती कपडे वापरा."
            ),
        },
    ),
    KnowledgeEntry(
        topic="scam_otp_safety",
        patterns=(
            r"(otp|scam|fraud|kyc|bank call|unknown link|lottery|upi pin|पिन|ओटीपी|धोखा|फसवणूक)",
        ),
        responses={
            "en": (
                "Never share your OTP, ATM PIN, UPI PIN, or Aadhaar details with anyone on the phone. "
                "Real banks never ask for your OTP. If anything feels suspicious, hang up, ask your family, or call 1930."
            ),
            "hi": (
                "अपना ओटीपी, एटीएम पिन या यूपीआई पिन फोन पर किसी को भी न बताएं। "
                "कोई भी बैंक फोन पर ओटीपी नहीं मांगता। शक होने पर कॉल काट दें, परिवार से पूछें या 1930 पर कॉल करें।"
            ),
            "mr": (
                "तुमचा ओटीपी, एटीएम पिन किंवा यूपीआय पिन फोनवर कोणालाही सांगू नका. "
                "कोणतीही बँक ओटीपी विचारत नाही. संशय आल्यास कॉल बंद करा, कुटुंबाला विचारा किंवा 1930 वर कॉल करा."
            ),
        },
    ),
    KnowledgeEntry(
        topic="joint_and_mobility_care",
        patterns=(
            r"(knee pain|joint pain|back pain|stiff|ghutne|कमर दर्द|घुटनों में दर्द|गुडघेदुखी|पाठदुखी)",
        ),
        responses={
            "en": (
                "Rest the joint, avoid sitting on the floor or lifting heavy things, and use a warm compress if comfortable. "
                "Walk slowly inside with support if needed, and ask your doctor before taking any pain medicine."
            ),
            "hi": (
                "जोड़ों को आराम दें, भारी सामान उठाने या जमीन पर बैठने से बचें। हल्की गर्म सिंकाई से आराम मिल सकता है। "
                "बिना डॉक्टर से पूछे दर्द की गोली न लें और तकलीफ बढ़े तो डॉक्टर को दिखाएं।"
            ),
            "mr": (
                "सांध्यांना आराम द्या, जड वस्तू उचलणे किंवा जमिनीवर बसणे टाळा. कोमट शेक घेतल्यास आराम मिळू शकतो. "
                "डॉक्टरांना विचारल्याशिवाय वेदनाशामक गोळी घेऊ नका."
            ),
        },
        requires_disclaimer=True,
    ),
    KnowledgeEntry(
        topic="emotional_care_sadness",
        patterns=(
            r"(sad|upset|anxious|worried|scared|missing family|udaas|dukhi|उदास|अकेला|घबराहट|वाइट वाट|एकटे)",
        ),
        responses={
            "en": (
                "I am right here with you, and it is completely okay to feel this way. "
                "Take a slow breath, have a sip of water, and if you want I can help remind you to call your family or play a calm story."
            ),
            "hi": (
                "मैं आपके साथ हूं, आप अकेले नहीं हैं। "
                "एक धीमी गहरी सांस लीजिए, थोड़ा पानी पीजिए। अगर आप चाहें तो मैं परिवार से बात करने की याद दिलाऊं या कोई अच्छी कहानी सुनाऊं?"
            ),
            "mr": (
                "मी तुमच्यासोबत आहे, तुम्ही अजिबात एकटे नाही आहात. "
                "एक शांत श्वास घ्या आणि थोडे पाणी प्या. हवे असल्यास मी कुटुंबीयांना फोन करायला मदत करू का किंवा एखादी गोष्ट सांगू?"
            ),
        },
    ),
    KnowledgeEntry(
        topic="carevaani_help",
        patterns=(
            r"(what can you do|how to use|help me use|kya kar sakte|कैसे इस्तेमाल|कसे वापरायचे)",
        ),
        responses={
            "en": (
                "I can remind you about your medicines, daily tasks, and doctor visits, read them aloud, "
                "share safe health tips, and trigger Emergency SOS for 112 whenever you need urgent help."
            ),
            "hi": (
                "मैं आपको दवाइयों, दैनिक कामों और डॉक्टर की अपॉइंटमेंट की याद दिला सकती हूं, उन्हें पढ़कर सुना सकती हूं, "
                "सुरक्षित स्वास्थ्य सुझाव दे सकती हूं और आपातकाल में 112 मदद दिखा सकती हूं।"
            ),
            "mr": (
                "मी तुम्हाला औषधे, दैनंदिन कामे आणि डॉक्टरांच्या भेटींची आठवण करून देऊ शकते, त्या वाचून दाखवू शकते, "
                "सुरक्षित आरोग्य माहिती देऊ शकते आणि आणीबाणीत 112 मदत दाखवू शकते."
            ),
        },
    ),
    KnowledgeEntry(
        topic="gratitude_farewell",
        patterns=(
            r"\b(thank\s*you|thanks|shukriya|dhanyavaad|dhanyawad|bye|good\s*night|shubh\s*ratri)\b",
            r"(धन्यवाद|शुक्रिया|शुभ रात्रि|आभार)",
        ),
        responses={
            "en": "You are most welcome. Take good care of yourself, and tap the microphone anytime you need me.",
            "hi": "आपका बहुत स्वागत है। अपना ध्यान रखिए, जब भी ज़रूरत हो बस माइक दबाकर मुझसे बात कर लीजिए।",
            "mr": "तुमचे मनापासून स्वागत आहे. स्वतःची काळजी घ्या, गरज पडल्यास कधीही माइक दाबून बोला.",
        },
    ),
)


class KnowledgeBase:
    """Fast multilingual lookup over CareVaani's curated elderly-care knowledge base."""

    @staticmethod
    def _short_lang(language: str) -> str:
        short = (language or "en").split("-")[0].lower().strip()
        return short if short in ("en", "hi", "mr") else "en"

    @classmethod
    def lookup(cls, text: str, language: str = "en") -> Optional[dict]:
        """Return matching knowledge entry response dict or None."""
        cleaned = (text or "").strip()
        if not cleaned:
            return None
        lang = cls._short_lang(language)
        for entry in CAREVAANI_KNOWLEDGE_BASE:
            for pattern in entry.patterns:
                if re.search(pattern, cleaned, flags=re.IGNORECASE):
                    return {
                        "topic": entry.topic,
                        "text": entry.responses.get(lang) or entry.responses["en"],
                        "requires_disclaimer": entry.requires_disclaimer,
                    }
        return None


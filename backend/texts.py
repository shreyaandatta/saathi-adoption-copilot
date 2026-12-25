"""Everything Saathi says on its own, in three languages.

The journey is worded here and not by the model, so the sentences that carry
figures, consent or a refusal are fixed, reviewable and free of charge.
"""

from __future__ import annotations

LANGUAGES = {
    "en": "simple English",
    "hinglish": "Hinglish (everyday Hindi written in Roman letters)",
    "hi": "simple Hindi in Devanagari script",
}


def rupees(n: float) -> str:
    """Indian digit grouping: 2500000 -> ₹25,00,000."""
    digits = str(abs(round(n)))
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ("-" if round(n) < 0 else "") + "₹" + ",".join([*groups, tail])


_TEXT: dict[str, dict[str, str]] = {
    "nudge_FD": {
        "en": "Namaste {name}! You have {balance} sitting in savings. Part of it could be earning more. Want to see how?",
        "hinglish": "Namaste {name}! Aapke savings mein {balance} pade hain. Iska kuch hissa zyada kama sakta hai. Dekhna chahenge kaise?",
        "hi": "नमस्ते {name}! आपके बचत खाते में {balance} हैं। इसका कुछ हिस्सा ज़्यादा कमा सकता है। देखना चाहेंगे कैसे?",
    },
    "nudge_SIP": {
        "en": "Namaste {name}! You usually have about {surplus} left over each month. A small part could start building up. Want to see how?",
        "hinglish": "Namaste {name}! Har mahine aapke paas lagbhag {surplus} bach jaate hain. Thoda sa hissa jodna shuru karein? Dekhna chahenge kaise?",
        "hi": "नमस्ते {name}! हर महीने आपके पास लगभग {surplus} बच जाते हैं। इसमें से थोड़ा जोड़ना शुरू कर सकते हैं। देखना चाहेंगे कैसे?",
    },
    "nudge_TERM": {
        "en": "Namaste {name}! Your family has no term cover yet. Want to see what it would cost?",
        "hinglish": "Namaste {name}! Aapke parivaar ke liye abhi term cover nahi hai. Kitna kharcha aayega, dekhna chahenge?",
        "hi": "नमस्ते {name}! आपके परिवार के लिए अभी टर्म कवर नहीं है। कितना खर्च आएगा, देखना चाहेंगे?",
    },
    "greet": {
        "en": "Hello {name}! Ask me about idle money, a Fixed Deposit, a SIP or term insurance. I can explain it and set it up with you.",
        "hinglish": "Namaste {name}! Bachat, Fixed Deposit, SIP ya term insurance ke baare mein poochhiye. Main samjha bhi sakta hoon aur set up bhi kar sakta hoon.",
        "hi": "नमस्ते {name}! बचत, फिक्स्ड डिपॉज़िट, एसआईपी या टर्म इंश्योरेंस के बारे में पूछिए। मैं समझा भी सकता हूँ और शुरू भी करवा सकता हूँ।",
    },
    "unclear": {
        "en": "Sorry, I didn't catch that. You could ask \"what can I do with my savings?\" or \"tell me about an FD\".",
        "hinglish": "Maaf kijiye, main samjha nahi. Aap poochh sakte hain \"mere paise ka kya karun?\" ya \"FD ke baare mein batao\".",
        "hi": "माफ़ कीजिए, मैं समझा नहीं। आप पूछ सकते हैं \"मेरे पैसे का क्या करूँ?\" या \"एफडी के बारे में बताओ\"।",
    },
    "no_answer": {
        "en": "I can't give you a reliable answer to that. For anything beyond savings, FD, SIP and term insurance, please ask your branch.",
        "hinglish": "Iska pakka jawab main nahi de sakta. Savings, FD, SIP aur term insurance ke alawa kuch ho to apni branch se poochhiye.",
        "hi": "इसका पक्का जवाब मैं नहीं दे सकता। बचत, एफडी, एसआईपी और टर्म इंश्योरेंस के अलावा कुछ हो तो अपनी शाखा से पूछिए।",
    },
    "balance": {
        "en": "Your savings balance is {balance}.",
        "hinglish": "Aapke savings account mein {balance} hain.",
        "hi": "आपके बचत खाते में {balance} हैं।",
    },
    "declined": {
        "en": "No problem. Nothing has been set up. Ask me whenever you like.",
        "hinglish": "Koi baat nahi. Kuch bhi set up nahi hua hai. Jab chahein tab poochhiye.",
        "hi": "कोई बात नहीं। कुछ भी शुरू नहीं हुआ है। जब चाहें तब पूछिए।",
    },
    "offer_ask": {
        "en": "Shall I set it up? You can also change the amount or the time.",
        "hinglish": "Set up kar dun? Aap rakam ya samay badal bhi sakte hain.",
        "hi": "शुरू कर दूँ? आप रकम या समय बदल भी सकते हैं।",
    },
    "offer_ask_TERM": {
        "en": "Shall I set it up? You can also change the cover.",
        "hinglish": "Set up kar dun? Aap cover badal bhi sakte hain.",
        "hi": "शुरू कर दूँ? आप कवर बदल भी सकते हैं।",
    },
    "updated": {
        "en": "Done, I've changed it.",
        "hinglish": "Theek hai, badal diya.",
        "hi": "ठीक है, बदल दिया।",
    },
    "adjusted": {
        "en": "I've kept it within what's allowed for you: between {low} and {high}{years}.",
        "hinglish": "Aapke liye jo limit hai, usi mein rakha hai: {low} se {high} tak{years}.",
        "hi": "इसे आपके लिए तय सीमा में रखा है: {low} से {high} तक{years}।",
    },
    "adjusted_years": {
        "en": ", for {low} to {high} years",
        "hinglish": ", {low} se {high} saal ke liye",
        "hi": ", {low} से {high} साल के लिए",
    },
    "staged": {
        "en": "Here is exactly what will happen. Enter the OTP to go ahead. Nothing moves until you do.",
        "hinglish": "Yeh dekhiye, bilkul yahi hoga. Aage badhne ke liye OTP daaliye. Uske bina kuch nahi hoga.",
        "hi": "यह देखिए, बिल्कुल यही होगा। आगे बढ़ने के लिए ओटीपी डालिए। उसके बिना कुछ नहीं होगा।",
    },
    "use_card": {
        "en": "It's ready and waiting. Enter the OTP in the card above, or say cancel.",
        "hinglish": "Sab taiyaar hai. Upar card mein OTP daaliye, ya cancel boliye.",
        "hi": "सब तैयार है। ऊपर कार्ड में ओटीपी डालिए, या कैंसल बोलिए।",
    },
    "already": {
        "en": "You already have that set up. Want to see something else that fits you?",
        "hinglish": "Yeh to aapke paas pehle se hai. Kuch aur dekhna chahenge jo aapke liye sahi ho?",
        "hi": "यह तो आपके पास पहले से है। कुछ और देखना चाहेंगे जो आपके लिए सही हो?",
    },
    "ineligible": {
        "en": "The bank's rules don't allow {product} for you right now. Want to see something that does fit?",
        "hinglish": "Bank ke niyam ke hisaab se {product} abhi aapke liye nahi ho sakta. Jo sahi baithta hai, woh dekhna chahenge?",
        "hi": "बैंक के नियमों के हिसाब से {product} अभी आपके लिए नहीं हो सकता। जो सही बैठता है, वह देखना चाहेंगे?",
    },
    "nothing_left": {
        "en": "You're all set for now. I have nothing else to suggest today.",
        "hinglish": "Abhi ke liye sab ho gaya. Aaj aur kuch sujhane ko nahi hai.",
        "hi": "अभी के लिए सब हो गया। आज और कुछ सुझाने को नहीं है।",
    },
    "booked": {
        "en": "Done. {summary} is set up.",
        "hinglish": "Ho gaya. {summary} set up ho gaya hai.",
        "hi": "हो गया। {summary} शुरू हो गया है।",
    },
    "wrong_otp": {
        "en": "That OTP didn't match. Tries left: {left}.",
        "hinglish": "OTP sahi nahi hai. Bache hue mauke: {left}.",
        "hi": "ओटीपी सही नहीं है। बचे हुए मौके: {left}।",
    },
    "otp_locked": {
        "en": "Too many wrong tries, so I've cancelled it. Nothing has moved. Ask me again whenever you're ready.",
        "hinglish": "Kai baar galat OTP dala gaya, isliye maine cancel kar diya. Kuch bhi nahi hua. Jab taiyaar hon, phir se poochhiye.",
        "hi": "कई बार गलत ओटीपी डाला गया, इसलिए मैंने कैंसल कर दिया। कुछ भी नहीं हुआ। जब तैयार हों, फिर से पूछिए।",
    },
    "nothing_staged": {
        "en": "There's nothing waiting to be confirmed.",
        "hinglish": "Confirm karne ke liye abhi kuch nahi hai.",
        "hi": "कन्फर्म करने के लिए अभी कुछ नहीं है।",
    },
    "limited": {
        "en": "Smart replies are resting, so I'm using basic mode. Short questions work best.",
        "hinglish": "Smart jawab abhi aaram par hain, isliye basic mode chal raha hai. Chhote sawal poochhiye.",
        "hi": "स्मार्ट जवाब अभी आराम पर हैं, इसलिए बेसिक मोड चल रहा है। छोटे सवाल पूछिए।",
    },
    "fd_summary": {
        "en": "Fixed Deposit of {amount} for {years} years",
        "hinglish": "{amount} ka Fixed Deposit, {years} saal ke liye",
        "hi": "{amount} का फिक्स्ड डिपॉज़िट, {years} साल के लिए",
    },
    "fd_illustration": {
        "en": "At about {rate}% a year, {amount} could grow to around {result} in {years} years. {left} stays free in your savings. This is an illustration, not a guarantee.",
        "hinglish": "Lagbhag {rate}% saalana par {amount}, {years} saal mein kareeb {result} ho sakte hain. {left} aapke savings mein khule rahenge. Yeh sirf andaaza hai, guarantee nahi.",
        "hi": "लगभग {rate}% सालाना पर {amount}, {years} साल में करीब {result} हो सकते हैं। {left} आपके बचत खाते में खुले रहेंगे। यह सिर्फ़ अंदाज़ा है, गारंटी नहीं।",
    },
    "sip_summary": {
        "en": "SIP of {amount} a month for {years} years",
        "hinglish": "{amount} mahine ki SIP, {years} saal ke liye",
        "hi": "{amount} महीने की एसआईपी, {years} साल के लिए",
    },
    "sip_illustration": {
        "en": "{amount} a month adds up to {invested} over {years} years. If it grew {rate}% a year, that could be around {result}. Markets go up and down, so it could also be less.",
        "hinglish": "{amount} mahina, {years} saal mein {invested} ban jaata hai. Agar saal ka {rate}% badhe to kareeb {result} ho sakta hai. Market upar neeche hota hai, to kam bhi ho sakta hai.",
        "hi": "{amount} महीना, {years} साल में {invested} बन जाता है। अगर साल का {rate}% बढ़े तो करीब {result} हो सकता है। बाज़ार ऊपर-नीचे होता है, तो कम भी हो सकता है।",
    },
    "term_summary": {
        "en": "Term cover of {amount}",
        "hinglish": "{amount} ka term cover",
        "hi": "{amount} का टर्म कवर",
    },
    "term_illustration": {
        "en": "About {premium} a month gives your family {amount} of cover. The insurer decides the final premium after its checks.",
        "hinglish": "Lagbhag {premium} mahine mein parivaar ko {amount} ka cover milta hai. Final premium insurer apni jaanch ke baad tay karta hai.",
        "hi": "लगभग {premium} महीने में परिवार को {amount} का कवर मिलता है। अंतिम प्रीमियम बीमा कंपनी अपनी जाँच के बाद तय करती है।",
    },
}

_ONE_YEAR = {"en": (" 1 years", " 1 year")}


def say(key: str, lang: str, **values: object) -> str:
    text = _TEXT[key][lang].format(**values)
    old, new = _ONE_YEAR.get(lang, ("", ""))
    return text.replace(old, new) if old else text

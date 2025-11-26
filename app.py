import os
import logging
from flask import Flask, request, jsonify
import requests
from dotenv import load_dotenv
import bot_states as states

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Configuration
TELEGRAM_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_ADMIN_ID = os.getenv('TELEGRAM_ADMIN_ID')

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def send_telegram_message(chat_id, text, reply_markup=None):
    """Sends a message to a Telegram user."""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
        
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
    except Exception as e:
        logger.error(f"Failed to send to Telegram: {e}")

@app.route('/telegram', methods=['POST'])
def telegram_webhook():
    """Handles the state machine for the Telegram Bot."""
    update = request.get_json()
    
    if not update or 'message' not in update:
        return jsonify({'status': 'ignored'}), 200

    message = update['message']
    chat_id = message['chat']['id']
    text = message.get('text', '').strip()
    
    # Initialize session if not exists
    if chat_id not in states.user_sessions:
        states.user_sessions[chat_id] = {'state': states.START, 'data': {}}
    
    session = states.user_sessions[chat_id]
    current_state = session['state']

    # --- STATE MACHINE ---

    # 1. START or /start
    if text == '/start' or current_state == states.START:
        welcome_msg = (
            "Salut ! C’est OT Bot, je suis là pour t’aider pendant l’absence de l’administrateur.\n"
            "Que puis-je faire pour toi aujourd’hui ?\n\n"
            "Choisis un domaine (réponds avec le numéro) :\n"
        )
        for key, value in states.TOPICS.items():
            welcome_msg += f"{key}. {value}\n"
        
        send_telegram_message(chat_id, welcome_msg)
        session['state'] = states.WAITING_FOR_TOPIC
        return jsonify({'status': 'ok'}), 200

    # 2. WAITING FOR TOPIC
    elif current_state == states.WAITING_FOR_TOPIC:
        if text in states.TOPICS:
            session['data']['topic'] = states.TOPICS[text]
            send_telegram_message(chat_id, f"Tu as choisi : {states.TOPICS[text]}.\nPeux-tu me décrire exactement ce que tu veux ? (Minimum 30 caractères)")
            session['state'] = states.WAITING_FOR_DESCRIPTION
        else:
            send_telegram_message(chat_id, "Désolé, je ne peux répondre qu’aux sujets liés à nos services. Merci de choisir un numéro valide (1-7).")
    
    # 3. WAITING FOR DESCRIPTION
    elif current_state == states.WAITING_FOR_DESCRIPTION:
        if len(text) < 30:
            send_telegram_message(chat_id, f"C'est un peu court ({len(text)}/30 caractères). Peux-tu détailler un peu plus ?")
        else:
            session['data']['description'] = text
            send_telegram_message(chat_id, "Merci ! Pour finaliser, peux-tu me donner ton prénom ?")
            session['state'] = states.WAITING_FOR_FIRSTNAME

    # 4. WAITING FOR FIRSTNAME
    elif current_state == states.WAITING_FOR_FIRSTNAME:
        session['data']['firstname'] = text
        send_telegram_message(chat_id, "Et ton nom, s’il te plaît ?")
        session['state'] = states.WAITING_FOR_LASTNAME

    # 5. WAITING FOR LASTNAME
    elif current_state == states.WAITING_FOR_LASTNAME:
        session['data']['lastname'] = text
        send_telegram_message(chat_id, "Peux-tu aussi me donner ton numéro pour que nous puissions te recontacter ?")
        session['state'] = states.WAITING_FOR_PHONE

    # 6. WAITING FOR PHONE
    elif current_state == states.WAITING_FOR_PHONE:
        session['data']['phone'] = text
        
        # Send Confirmation to User
        send_telegram_message(chat_id, "Merci pour tes réponses ! Tes informations et ta demande ont été enregistrées et seront traitées dès que possible. À bientôt !")
        
        # Send Summary to Admin
        if TELEGRAM_ADMIN_ID:
            summary = (
                "🚀 **Nouvelle Demande Client**\n\n"
                f"👤 **Client**: {session['data'].get('firstname')} {session['data'].get('lastname')}\n"
                f"📱 **Tel**: {session['data'].get('phone')}\n"
                f"📂 **Sujet**: {session['data'].get('topic')}\n"
                f"📝 **Description**: {session['data'].get('description')}"
            )
            send_telegram_message(TELEGRAM_ADMIN_ID, summary)
        
        # Reset State
        session['state'] = states.START
        session['data'] = {}

    return jsonify({'status': 'ok'}), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)

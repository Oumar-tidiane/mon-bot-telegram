# States
START = 0
WAITING_FOR_TOPIC = 1
WAITING_FOR_DESCRIPTION = 2
WAITING_FOR_FIRSTNAME = 3
WAITING_FOR_LASTNAME = 4
WAITING_FOR_PHONE = 5

# In-memory storage: {chat_id: {'state': INT, 'data': {}}}
user_sessions = {}

# Topics
TOPICS = {
    "1": "Développement web et applications",
    "2": "Conception de site E-commerce",
    "3": "Cybersécurité et réseau",
    "4": "Intelligence artificielle",
    "5": "Design graphique / Marketing digital",
    "6": "E-commerce / Business digital",
    "7": "Digital / Présentation professionnelle"
}

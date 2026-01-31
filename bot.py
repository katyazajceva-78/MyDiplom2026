# bot.py
# Бот для ВКонтакте, разработанный в рамках дипломного проекта для сообщества "MyDiplom"

import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType
import json
from datetime import datetime

# Загрузка конфигурации
from config import TOKEN

# Инициализация VK API
vk_session = vk_api.VkApi(token=TOKEN)
longpoll = VkLongPoll(vk_session)
vk = vk_session.get_api()

# Функция для получения информации о пользователе
def get_user_info(user_id):
    user = vk.users.get(user_ids=user_id, fields='sex,city,bdate')[0]
    return user

# Функция для поиска пользователей
def search_users(age_from, age_to, sex, city):
    users = vk.users.search(
        age_from=age_from,
        age_to=age_to,
        sex=sex,
        city=city,
        has_photo=1,
        count=10,
        fields='photo_max'
    )
    return users['items']

# Функция для получения популярных фотографий
def get_popular_photos(user_id):
    photos = vk.photos.get(
        owner_id=user_id,
        album_id='profile',
        extended=1
    )
    photos.sort(key=lambda x: x['likes']['count'], reverse=True)
    return photos[:3]

# Функция для добавления пользователя в избранное
def add_to_favorites(user_data):
    favorites = load_favorites()
    favorites.append(user_data)
    save_favorites(favorites)

# Функция для загрузки избранного
def load_favorites():
    try:
        with open('favorites.json', 'r') as file:
            return json.load(file)
    except FileNotFoundError:
        return []

# Функция для сохранения избранного
def save_favorites(data):
    with open('favorites.json', 'w') as file:
        json.dump(data, file, indent=4)

# Функция для вывода списка избранных
def show_favorites(user_id):
    favorites = load_favorites()
    for user in favorites:
        vk.messages.send(
            user_id=user_id,
            message=f"{user['first_name']} {user['last_name']}: {user['profile_url']}",
            random_id=0
        )

# Основной цикл бота
for event in longpoll.listen():
    if event.type == VkEventType.MESSAGE_NEW and event.to_me:
        user_id = event.user_id
        message = event.text.lower()

        if message == 'начать':
            user_info = get_user_info(user_id)
            age_from = 18
            age_to = 30
            sex = 1 if user_info['sex'] == 2 else 2
            city = user_info['city']['id']
            users = search_users(age_from, age_to, sex, city)

            for user in users:
                photos = get_popular_photos(user['id'])
                vk.messages.send(
                    user_id=user_id,
                    message=f"{user['first_name']} {user['last_name']}\n{user['photo_max']}",
                    attachment=','.join([f"photo{user['id']}_{photo['id']}" for photo in photos]),
                    random_id=0
                )

        elif message == 'избранное':
            show_favorites(user_id)

        elif message.startswith('добавить'):
            vk_id = int(message.split()[1])
            user_data = {
                "vk_id": vk_id,
                "first_name": "Имя",
                "last_name": "Фамилия",
                "profile_url": f"https://vk.com/id{vk_id}",
                "photos": [],
                "saved_at": datetime.now().isoformat()
            }
            add_to_favorites(user_data)
            vk.messages.send(
                user_id=user_id,
                message="Пользователь добавлен в избранное.",
                random_id=0
            )
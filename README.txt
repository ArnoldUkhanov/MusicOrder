Практическое приложение к теме 229. Требуются Python 3.8+ и JDK 11+.
В каталоге уже есть две версии WAV и база с результатами приёмки.
Из каталога проекта запустите python verify.py. Проверки используют временную БД.
Для генерации с нуля скопируйте только исходники и schema.sql в новую папку
и запустите python demo.py. Затем выполните python verify.py.
Новая поставка: python studio.py studio.sqlite 3 путь_к_файлу.wav
Java отдельно: javac Check.java
java Check 48000 2 16 8 48000 2 16 384000
История исходников: git clone history.bundle source

Карточка заказа с техническими решениями по всем версиям:
python passport.py studio.sqlite 229
Готовый результат для демонстрации: order-229.txt.

# Лабораторна робота №4 — Docker та Linux CLI

## Тема
Docker та контейнеризація

## Модель
Автоматизоване складання розкладу занять — Генетичний алгоритм (5 семестр)

## Автор
Акімов Андрій, група АІ-231

## Варіант
Непарний → MODE=comfort

---

## Структура проєкту

```
lab1-computational-methods/
├── main.py               # Генетичний алгоритм + MODE
├── app.py                # Flask веб-сервер
├── Dockerfile            # Збірка образу
├── docker-compose.yml    # Мережа (app + redis)
├── requirements.txt      # Залежності
├── .dockerignore
└── README.md
```

---

## Режими роботи (MODE)

| MODE    | Популяція | Ітерації | Мутація | Варіант  |
|---------|-----------|----------|---------|----------|
| comfort | 100       | 1000     | 0.1     | Непарний |
| eco     | 50        | 300      | 0.2     | Парний   |

---

## Запуск

### Без Docker
```bash
pip install -r requirements.txt
python main.py
```

### Docker — базовий запуск (MODE=comfort)
```bash
docker build -t schedule-optimizer .
docker run --rm -e MODE=comfort schedule-optimizer
```

### Docker — зі збереженням результатів
```bash
docker run --rm -e MODE=comfort -v $(pwd)/output:/app/output schedule-optimizer
```

### Docker — Flask сервер з портом
```bash
docker run --rm -p 8080:5000 -e MODE=comfort -e APP_MODE=development schedule-optimizer python app.py
```

### Docker Compose — мережа контейнерів
```bash
docker compose up
docker compose down
```

-- Seed data для gym_tracker

-- Группы мышц
INSERT INTO muscle_groups (name) VALUES
    ('Грудь'),
    ('Спина'),
    ('Ноги'),
    ('Плечи'),
    ('Руки'),
    ('Общее')
ON CONFLICT (name) DO NOTHING;

-- Популярные упражнения
INSERT INTO exercises (name, muscle_group_id, exercise_type) VALUES
    ('Жим лёжа', (SELECT id FROM muscle_groups WHERE name = 'Грудь'), 'compound'),
    ('Жим на наклонной скамье', (SELECT id FROM muscle_groups WHERE name = 'Грудь'), 'compound'),
    ('Жим узким хватом', (SELECT id FROM muscle_groups WHERE name = 'Грудь'), 'compound'),
    ('Жим гантелей лёжа', (SELECT id FROM muscle_groups WHERE name = 'Грудь'), 'compound'),
    ('Отжимания на брусьях', (SELECT id FROM muscle_groups WHERE name = 'Грудь'), 'compound'),

    ('Становая тяга', (SELECT id FROM muscle_groups WHERE name = 'Спина'), 'compound'),
    ('Тяга штанги в наклоне', (SELECT id FROM muscle_groups WHERE name = 'Спина'), 'compound'),
    ('Тяга верхнего блока', (SELECT id FROM muscle_groups WHERE name = 'Спина'), 'compound'),
    ('Тяга горизонтального блока', (SELECT id FROM muscle_groups WHERE name = 'Спина'), 'compound'),
    ('Подтягивания с весом', (SELECT id FROM muscle_groups WHERE name = 'Спина'), 'compound'),

    ('Приседания со штангой', (SELECT id FROM muscle_groups WHERE name = 'Ноги'), 'compound'),
    ('Фронтальные приседания', (SELECT id FROM muscle_groups WHERE name = 'Ноги'), 'compound'),
    ('Жим ногами', (SELECT id FROM muscle_groups WHERE name = 'Ноги'), 'compound'),
    ('Румынская тяга', (SELECT id FROM muscle_groups WHERE name = 'Ноги'), 'compound'),
    ('Выпады со штангой', (SELECT id FROM muscle_groups WHERE name = 'Ноги'), 'compound'),
    ('Сгибания ног лёжа', (SELECT id FROM muscle_groups WHERE name = 'Ноги'), 'isolation'),
    ('Разгибания ног сидя', (SELECT id FROM muscle_groups WHERE name = 'Ноги'), 'isolation'),
    ('Подъём на носки стоя', (SELECT id FROM muscle_groups WHERE name = 'Ноги'), 'isolation'),

    ('Армейский жим', (SELECT id FROM muscle_groups WHERE name = 'Плечи'), 'compound'),
    ('Махи гантелями в стороны', (SELECT id FROM muscle_groups WHERE name = 'Плечи'), 'isolation'),

    ('Подъём штанги на бицепс', (SELECT id FROM muscle_groups WHERE name = 'Руки'), 'isolation'),
    ('Сгибания рук с гантелями молот', (SELECT id FROM muscle_groups WHERE name = 'Руки'), 'isolation'),
    ('Французский жим', (SELECT id FROM muscle_groups WHERE name = 'Руки'), 'isolation'),
    ('Разгибания рук на блоке', (SELECT id FROM muscle_groups WHERE name = 'Руки'), 'isolation'),

    ('Скручивания на пресс', (SELECT id FROM muscle_groups WHERE name = 'Общее'), 'isolation')
ON CONFLICT (name) DO NOTHING;

-- Тестовые пользователи
INSERT INTO users (username, full_name, role) VALUES
    ('admin', 'Системный Администратор', 'admin'),
    ('trainer_ivan', 'Иван Петров', 'trainer'),
    ('trainer_maria', 'Мария Сидорова', 'trainer'),
    ('athlete_alex', 'Алексей Иванов', 'athlete'),
    ('athlete_dmitry', 'Дмитрий Смирнов', 'athlete'),
    ('athlete_anna', 'Анна Козлова', 'athlete')
ON CONFLICT (username) DO NOTHING;

-- Привязки тренер ↔ атлет
INSERT INTO trainer_athletes (trainer_id, athlete_id) VALUES
    ((SELECT id FROM users WHERE username = 'trainer_ivan'), (SELECT id FROM users WHERE username = 'athlete_alex')),
    ((SELECT id FROM users WHERE username = 'trainer_ivan'), (SELECT id FROM users WHERE username = 'athlete_dmitry')),
    ((SELECT id FROM users WHERE username = 'trainer_maria'), (SELECT id FROM users WHERE username = 'athlete_anna'))
ON CONFLICT DO NOTHING;

-- Тренировочный цикл для примера
INSERT INTO training_cycles (athlete_id, trainer_id, title, starts_on, ends_on, notes)
VALUES (
    (SELECT id FROM users WHERE username = 'athlete_alex'),
    (SELECT id FROM users WHERE username = 'trainer_ivan'),
    'Силовой цикл — зима 2026',
    '2026-12-01',
    '2027-02-28',
    'Фокус на базовых упражнениях: жим, присед, тяга'
)
ON CONFLICT DO NOTHING;

-- Целевые показатели для цикла
INSERT INTO training_targets (cycle_id, exercise_id, target_weight, target_reps, target_sets, recommendation)
VALUES
    (
        (SELECT id FROM training_cycles WHERE title = 'Силовой цикл — зима 2026' LIMIT 1),
        (SELECT id FROM exercises WHERE name = 'Жим лёжа'),
        100.0,
        5,
        5,
        'Работай в диапазоне 3-5 повторений, отдых 3-4 минуты между подходами'
    ),
    (
        (SELECT id FROM training_cycles WHERE title = 'Силовой цикл — зима 2026' LIMIT 1),
        (SELECT id FROM exercises WHERE name = 'Приседания со штангой'),
        120.0,
        5,
        5,
        'Присед до параллели, контролируй технику'
    ),
    (
        (SELECT id FROM training_cycles WHERE title = 'Силовой цикл — зима 2026' LIMIT 1),
        (SELECT id FROM exercises WHERE name = 'Становая тяга'),
        140.0,
        3,
        3,
        'Классическая становая, следи за спиной'
    )
ON CONFLICT DO NOTHING;

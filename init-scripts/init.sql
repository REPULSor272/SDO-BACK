DROP TABLE IF EXISTS "Solution";
DROP TABLE IF EXISTS "TestCase";
DROP TABLE IF EXISTS "Task";
DROP TABLE IF EXISTS "Group_Subject";
DROP TABLE IF EXISTS "TeacherHasGroups";
DROP TABLE IF EXISTS "User";
DROP TABLE IF EXISTS "Group";
DROP TABLE IF EXISTS "Faculty";
DROP TABLE IF EXISTS "Subject";
DROP TABLE IF EXISTS "UserTaskAttempt";

CREATE TABLE "Faculty"
(
    id   SERIAL PRIMARY KEY,
    name VARCHAR(255) UNIQUE NOT NULL
);

CREATE TABLE "Group"
(
    id      SERIAL PRIMARY KEY,
    name    VARCHAR(32) UNIQUE NOT NULL,
    faculty INTEGER REFERENCES "Faculty" (id)
);

CREATE TABLE "User"
(
    id             SERIAL PRIMARY KEY,
    username       VARCHAR(64) UNIQUE NOT NULL,
    password       VARCHAR(255)       NOT NULL,
    "roleType"     VARCHAR(10)        NOT NULL DEFAULT 'student',
    "studyGroup"   INTEGER REFERENCES "Group" (id) ON DELETE CASCADE,
    form_education VARCHAR(255)       NOT NULL DEFAULT 'Не указано',
    first_name     VARCHAR(64)        NOT NULL DEFAULT 'Не указано',
    last_name      VARCHAR(64)        NOT NULL DEFAULT 'Не указано',
    middle_name    VARCHAR(64)                 DEFAULT 'Не указано'
);

CREATE TABLE "TeacherHasGroups"
(
    id         SERIAL PRIMARY KEY,
    teacher_id INTEGER REFERENCES "User" (id),
    group_id   INTEGER REFERENCES "Group" (id)
);

CREATE TABLE "Subject"
(
    id   SERIAL PRIMARY KEY,
    name VARCHAR(64) UNIQUE NOT NULL
);

CREATE TABLE "Group_Subject"
(
    group_id   integer NOT NULL
        REFERENCES "Group" (id) ON DELETE CASCADE,
    subject_id integer NOT NULL
        REFERENCES "Subject" (id) ON DELETE CASCADE,
    PRIMARY KEY (group_id, subject_id)
);

CREATE TABLE "Task"
(
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(128) NOT NULL,
    description     VARCHAR(2048),
    teacher_formula VARCHAR,
    input_variables VARCHAR,
    status          VARCHAR CHECK ( status IN ('published', 'unpublished') ),
    max_attempts INTEGER NOT NULL DEFAULT 100,
    "maxCodeLength" INTEGER,
    "maxExecutionTimeSec" DOUBLE PRECISION,
    "maxMemoryMb" DOUBLE PRECISION,
    "maxVariables" INTEGER,
    "allowedLibs" JSONB NOT NULL DEFAULT '[]'::jsonb,
    "Subject_id"    INTEGER      NOT NULL REFERENCES "Subject" (id) ON DELETE CASCADE,
    "Group_id"      INTEGER      REFERENCES "Group" (id) ON DELETE SET NULL
);

CREATE TABLE "Solution"
(
    id                  SERIAL PRIMARY KEY,
    code                TEXT    NOT NULL,
    mark                INTEGER,
    is_hidden           BOOLEAN DEFAULT false,
    "lengthTestResult"  BOOLEAN,
    "formulaTestResult" BOOLEAN,
    "autoTestResult"    INTEGER,
    status              VARCHAR,
    test_result         JSONB,
    "codeLength"        INTEGER,
    "executionTime"     DOUBLE PRECISION,
    "memoryUsedMb"      DOUBLE PRECISION,
    "usedVariables" INTEGER,
    "User_id"           INTEGER NOT NULL REFERENCES "User" (id) ON DELETE CASCADE,
    "Task_id"           INTEGER REFERENCES "Task" (id) ON DELETE CASCADE
);

CREATE TABLE "TestCase"
(
    id        SERIAL PRIMARY KEY,
    inp       VARCHAR(512) NOT NULL,
    out       VARCHAR(512) NOT NULL,
    "Task_id" INTEGER REFERENCES "Task" (id) ON DELETE CASCADE
);

CREATE TABLE "UserTaskAttempt"
(
    id            SERIAL PRIMARY KEY,
    "User_id"     INTEGER NOT NULL REFERENCES "User" (id) ON DELETE CASCADE,
    "Task_id"     INTEGER NOT NULL REFERENCES "Task" (id) ON DELETE CASCADE,
    attempts_used INTEGER NOT NULL DEFAULT 0,
    attempts_all  INTEGER NOT NULL DEFAULT 0,
    UNIQUE ("User_id", "Task_id")
);

INSERT INTO "Faculty" (name)
VALUES ('Информационные системы и технологии'),
       ('Вычислительная техника и программное обеспечение');

INSERT INTO "Group" (name, faculty)
VALUES ('211-365', 1),
       ('211-366', 1),
       ('211-367', 2),
       ('211-368', 2),
       ('-', 1);

-- Добавление пользователей
INSERT INTO "User" (username, password, "roleType", "studyGroup", form_education, first_name, last_name,
                    middle_name)
VALUES ('teacher', '$2b$12$Zjte0t1hy0QnGzpmnTwJde8XYqhiLo/cv6fivmzkjMemePpfgCVb6', 'teacher', 5, '', 'Денис',
        'Калмыков', 'Денисович'),
       ('student', '$2b$12$5ImiBdOUuTQUa.vd2ny77.C/0z680mp4NgYTNBz2FbifEJJjQGrii', 'student', 1, 'Очная',
        'Василий', 'Шубенок', 'Валерьевич');

INSERT INTO "User" (username, password, "roleType", "studyGroup", form_education, first_name, last_name,
                    middle_name)
VALUES ('student1', '$2b$12$XNbHnyBI78ZbxKR8qNJ4T.hu5sPDfxD2Oct8jjXcoBv2vQn5KpuWm', 'student', 1, 'Очная', 'Алексей', 'Иванов', 'Сергеевич'),
       ('student2', '$2b$12$XCG.swwpv36LOszqxPkAMOpcnALtuxFLIRDtxvaIUeluQebRk2H96', 'student', 1, 'Очная', 'Мария', 'Петрова', 'Андреевна'),
       ('student3', '$2b$12$nt0Z.Lt9VP/ovGYz/76jOecfPfr9bwV8e7mIn26ekNjqSrBmNzHsW', 'student', 1, 'Очная', 'Дмитрий', 'Смирнов', 'Игоревич'),
       ('student4', '$2b$12$NhucCNA5T5TlbFvzCdXdI.ofYgVBFXGGlYq/IYMCwEIujP1FTzkPO', 'student', 1, 'Очная', 'Анна', 'Кузнецова', 'Викторовна'),
       ('student5', '$2b$12$OrYQFb7jDolx/vs27jtPHe1E3XxVTFx8M8fYRmK0.EiCQLNpQWCb2', 'student', 1, 'Очная', 'Никита', 'Попов', 'Олегович'),
       ('student6', '$2b$12$AaMz/DopQNRWfqKbyzji1uJ1TPC6PtfsFDt7ZHvscxUDwYJ1hqFG6', 'student', 2, 'Очная', 'Екатерина', 'Соколова', 'Павловна'),
       ('student7', '$2b$12$aGiTxT8qt586M1w0UZdyvOtHnzSmKl4zwuBsgS7EXX6HCrb8uUxwa', 'student', 2, 'Очная', 'Артём', 'Лебедев', 'Максимович'),
       ('student8', '$2b$12$tdxW1T2ujsqThuo0p1Ec7.dCCPPY74T6eFinMamLlidNKZwa7pn96', 'student', 2, 'Очная', 'Ольга', 'Козлова', 'Дмитриевна'),
       ('student9', '$2b$12$RMkIO5ZnqMXc.V/XHpajEua1mFcTWDFi6TpdMKHq0N6eZtbrsuIDm', 'student', 2, 'Очная', 'Кирилл', 'Новиков', 'Александрович'),
       ('student10', '$2b$12$dLuTL0YVXmMjkjdLml1csOZqMiFKW0F7fp3y1nJgGsRqW0GuZlUfS', 'student', 2, 'Очная', 'Полина', 'Морозова', 'Евгеньевна');

INSERT INTO "TeacherHasGroups" (teacher_id, group_id)
VALUES (1, 1),
       (1, 2);

-- Добавление дисциплин
INSERT INTO "Subject" (name)
VALUES ('Python'),
       ('С++'),
       ('Java'),
       ('C#');

-- Привязка групп к дисциплинам
INSERT INTO "Group_Subject" (group_id, subject_id)
VALUES (1, 1),
       (1, 2),
       (1, 3),
       (1, 4),
       (2, 1),
       (2, 2),
       (2, 3),
       (2, 4),
       (3, 1),
       (3, 2),
       (3, 3),
       (3, 4),
       (4, 1),
       (4, 2),
       (4, 3),
       (4, 4);

-- Добавление заданий
INSERT INTO "Task" (name, "Subject_id", description, teacher_formula, input_variables, status,"Group_id")
VALUES ('Задание 1. Python - числовые типы', 1,
        'Задача на числовые типы\nПример входных данных: 1 2 3\nПример выходных данных: 0 2',
        'b1=a1+a2-a3\nb2=b1+a2', 'a1\na2\na3', 'published', 1),
       ('Задание 1. С++ - числовые типы', 2, 'Задача на числовые типы', 'c - d', 'a3, a4', 'published',1),
       ('Задание 2. Python - строки', 1, 'Задача на строки', 'a + b', 'a1, a2', 'published',1),
       ('Задание 2. С++ - строки', 2, 'Задача на строки', 'c - d', 'a3, a4', 'published',1),
       ('Задание 3. Python - списки', 1, 'Задача на списки', 'a + b', 'a1, a2', 'unpublished',1),
       ('Задание 3. С++ - списки', 2, 'Задача на списки', 'c - d', 'a3, a4', 'published',1),
       ('Задание 1. Java - числовые типы', 3, 'Задача на числовые типы', 'a + b', 'a1, a2', 'published',1),
       ('Задание 2. Java - строки', 3, 'Задача на строки', 'a + b', 'a1, a2', 'unpublished',1),
       ('Задание 3. Java - списки', 3, 'Задача на списки', 'a + b', 'a1, a2', 'unpublished',1),
       ('Задание 4. Java - массивы', 3, 'Задача на массивы', 'a + b', 'a1, a2', 'unpublished',1),
       ('Задание 5. Java - классы', 3, 'Задача на классы', 'a + b', 'a1, a2', 'published',1),
       ('Задание 1. C# - числовые типы', 4, 'Задача на числовые типы', 'a + b', 'a1, a2', 'published',1),
       ('Задание 2. C# - строки', 4, 'Задача на строки', 'a + b', 'a1, a2', 'unpublished',1),
       ('Задание 3. C# - списки', 4, 'Задача на списки', 'a + b', 'a1, a2', 'published',1),
       ('Задание 4. C# - массивы', 4, 'Задача на массивы', 'a + b', 'a1, a2', 'unpublished',1),
       ('Задание 5. C# - классы', 4, 'Задача на классы', 'a + b', 'a1, a2', 'published',1);

-- Добавление тестовых случаев
INSERT INTO "TestCase" (inp, out, "Task_id")
VALUES ('1 2 3', '0 2', 1),
       ('4 5 6', '3 8', 1),
       ('7 8 9', '6 14', 1),
       ('10 11 12', '9 20', 1),
       ('13 14 15', '12 26', 1),
       ('16 17 18', '15 32', 1),
       ('19 20 21', '18 38', 1),
       ('22 23 24', '21 44', 1),
       ('25 26 27', '24 50', 1),
       ('28 29 30', '27 56', 1),
       ('31 32 33', '30 62', 1),
       ('34 35 36', '33 68', 1),
       ('37 38 39', '36 74', 1),
       ('40 41 42', '39 80', 1),
       ('43 44 45', '42 86', 1),
       ('46 47 48', '45 92', 1),
       ('49 50 51', '48 98', 1),
       ('52 53 54', '51 104', 1),
       ('55 56 57', '54 110', 1),
       ('58 59 60', '57 116', 1);

-- Добавление решений
INSERT INTO "Solution" (code, "User_id", "Task_id")
VALUES ('print(''Hello, World!'')', 1, 1),
       ('print(''Hello, World!'')', 1, 3);
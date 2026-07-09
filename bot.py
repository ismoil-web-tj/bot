import os
import re
import sys
import time
import random
from io import BytesIO
import telebot
from telebot import types

# Безопасный импорт необязательных библиотек для парсинга документов
try:
    import pypdf
except ImportError:
    pypdf = None

try:
    import docx
except ImportError:
    docx = None


# =====================================================================
# 1. СИСТЕМА ЛОКАЛЬНЫХ БАЗ ЗНАНИЙ И ПРАВИЛ
# =====================================================================

class KnowledgeBase:
    """Хранилище семантических соответствий, технологических стеков и фраз."""
    
    # Списки навыков по ключевым профессиям
    TECH_STACKS = {
        "Python Developer": [
            "Python", "Django", "Flask", "FastAPI", "PostgreSQL", "Docker", "Git", 
            "Redis", "Celery", "SQLAlchemy", "REST API", "gRPC", "Pytest", "Linux", "CI/CD"
        ],
        "Frontend Developer": [
            "JavaScript", "TypeScript", "React", "Vue", "Angular", "HTML", "CSS", 
            "Sass", "Webpack", "Vite", "Redux", "Tailwind", "Next.js", "Git", "REST API"
        ],
        "DevOps Engineer": [
            "Docker", "Kubernetes", "Ansible", "Terraform", "CI/CD", "GitLab CI", 
            "GitHub Actions", "Linux", "Bash", "AWS", "Nginx", "Prometheus", "Grafana", "Python"
        ],
        "Data Scientist": [
            "Python", "SQL", "Pandas", "NumPy", "Scikit-Learn", "TensorFlow", "PyTorch", 
            "Machine Learning", "Deep Learning", "NLP", "Matplotlib", "Git", "Docker"
        ],
        "QA Engineer": [
            "Manual Testing", "SQL", "Git", "Postman", "Selenium", "Pytest", "Jira", 
            "Allure", "API Testing", "Python", "CI/CD", "QA", "Test Cases"
        ],
        "Mobile Developer": [
            "Swift", "Kotlin", "Java", "Flutter", "React Native", "iOS", "Android", 
            "Git", "REST API", "Xcode", "Android Studio", "Dart"
        ],
        "Go Developer": [
            "Go", "Golang", "Docker", "Kubernetes", "PostgreSQL", "gRPC", "REST API", 
            "Git", "Redis", "Kafka", "Microservices", "Gin", "Fiber"
        ],
        "C++ Developer": [
            "C++", "STL", "Boost", "Git", "CMake", "Linux", "Multithreading", "OOP", 
            "Qt", "Algorithms", "Data Structures"
        ],
        "Project/Product Manager": [
            "Agile", "Scrum", "Kanban", "Jira", "Confluence", "Product Metrics", 
            "Roadmapping", "SQL", "A/B Testing", "Analytics", "Product Backlog", "Product Strategy"
        ]
    }

    SOFT_SKILLS = [
        "коммуникабельность", "работа в команде", "тайм-менеджмент", "критическое мышление", 
        "решение проблем", "адаптивность", "лидерство", "эмпатия", "стрессоустойчивость", 
        "проактивность", "обучаемость", "самоорганизация", "наставничество", "mentoring", 
        "communication", "teamwork", "adaptability", "problem solving", "leadership"
    ]

    # Семантические маркеры разделов резюме
    SECTION_MARKERS = {
        "experience": ["опыт работы", "work experience", "профессиональный опыт", "трудовая деятельность", "опыт"],
        "education": ["образование", "education", "учебное заведение", "вуз", "академический опыт"],
        "skills": ["навыки", "skills", "стек технологий", "технологии", "ключевые навыки", "технологический стек"],
        "languages": ["языки", "languages", "иностранные языки", "владение языками"],
        "certificates": ["сертификаты", "certificates", "курсы", "дополнительное образование", "сертификация"],
        "projects": ["проекты", "projects", "портфолио", "portfolio", "мои проекты"]
    }

    # Шаблоны генерации динамических предложений
    DYNAMIC_TEMPLATES = {
        "how_to_improve": {
            "openings": [
                "Давай разберем, как превратить твое резюме в настоящий оффер-магнит. 😉 Вот пошаговый план улучшений:",
                "Твое резюме уже имеет неплохой фундамент, но дьявол кроется в деталях. Давай точечно прокачаем слабые места:",
                "Как опытный HR, скажу прямо: твое резюме можно сделать гораздо привлекательнее. Давай доработаем его!"
            ],
            "closings": [
                "\n\nПопробуй применить эти советы и загрузи резюме повторно — ты увидишь, как изменятся метрики!",
                "\n\nПомни: резюме должно рассказывать не о том, что ты *делал*, а о том, что ты *сделал* с измеримыми результатами.",
                "\n\nИсправление этих моментов сразу выделит тебя среди большинства конкурентов на рынке."
            ]
        },
        "junior_suitability": {
            "openings": [
                "Оценка шансов на Junior-позицию — это всегда баланс теории и практики. Давай взглянем на твои данные:",
                "Для входа на Junior-уровень планка сейчас довольно высока. Вот детальный разбор твоей готовности к старту:",
                "Давай объективно оценим твои шансы войти в коммерческую разработку как Junior с текущим багажом:"
            ],
            "closings": [
                "\n\nРезюме: тебе вполне по силам претендовать на Junior-роли, если закроешь пробелы со ссылками на код и пет-проектами.",
                "\n\nМой вердикт: шансы хорошие, но конкуренция огромна. Твое главное оружие — сильное портфолио и подготовка к техническим вопросам.",
                "\n\nРекомендую начать откликаться прямо сейчас, параллельно устраняя критические замечания. Опыт интервью — это тоже навык!"
            ]
        },
        "next_steps": {
            "openings": [
                "Для твоего стека технологий вектор развития выглядит очень прозрачно. Вот куда стоит двигаться дальше:",
                "Чтобы расти профессионально и увеличивать свой доход, я рекомендую сфокусироваться на следующих областях:",
                "Давай построим твою индивидуальную карту развития (Roadmap) на ближайшие полгода:"
            ],
            "closings": [
                "\n\nНе пытайся учить всё сразу. Выбери одно ключевое направление (например, базы данных или CI/CD пайплайны) и закрепи его на практике.",
                "\n\nКаждый новый изученный навык обязательно подтверждай небольшим микро-проектом на GitHub. Это лучшая инвестиция в карьеру.",
                "\n\nДвигайся по этому плану, и уже через несколько месяцев ты сможешь смело претендовать на более высокую планку грейда!"
            ]
        },
        "diploma_importance": {
            "openings": [
                "Вопрос о дипломе в IT — вечная тема для споров. Давай разберемся, как это работает на практике:",
                "Нужен ли диплом в резюме разработчика? Давай разберем отношение HR и техлидов к этому пункту:",
                "Диплом — это лишь один из кирпичиков твоей карьеры. Вот как стоит позиционировать свое образование:"
            ],
            "closings": [
                "\n\nВывод: если диплом профильный (IT/Математика/Физика) — обязательно оставь его. Если нет — смести акцент на коммерческие курсы и пет-проекты.",
                "\n\nНе переживай из-за отсутствия профильного диплома. Большинство работодателей оценивает реальные навыки и коммерческий опыт.",
                "\n\nМой совет: укажи его кратко в самом конце резюме. Твой GitHub и решенные кейсы всегда важнее «корочки»."
            ]
        },
        "increase_chances": {
            "openings": [
                "Конкуренция на рынке труда сейчас жесткая, поэтому нам нужно использовать эффективные приемы повышения конверсии резюме:",
                "Давай разберем неочевидные фишки, которые помогут твоему резюме проходить автоматические HR-фильтры (ATS) и цеплять взгляд рекрутера:",
                "Чтобы увеличить количество приглашений на созвон в несколько раз, примени следующие тактики:"
            ],
            "closings": [
                "\n\nИ не забывай писать сопроводительные письма! Короткий, емкий текст под конкретную вакансию существенно увеличивает открываемость резюме.",
                "\n\nИспользуй эти правила, активно отправляй отклики, и первый результат не заставит себя ждать.",
                "\n\nПомни: поиск работы — это тоже работа со своей воронкой конверсии. Сделай свое резюме безупречным."
            ]
        }
    }


# =====================================================================
# 2. МОДУЛИ ОБРАБОТКИ ТЕКСТА И СЕМАНТИЧЕСКОГО СЛИЧЕНИЯ
# =====================================================================

class TextProcessor:
    """Класс для очистки, нормализации и поиска паттернов в тексте резюме."""
    
    @staticmethod
    def clean_text(text):
        if not text:
            return ""
        return " ".join(text.split())

    @staticmethod
    def tokenize(text):
        # Разбиваем на токены для точечного сопоставления
        return re.findall(r'[a-zA-Zа-яА-ЯёЁ0-9+-]+', text.lower())

    @staticmethod
    def extract_contact_info(text):
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        phone_pattern = r'(?:\+7|8)[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}'
        emails = re.findall(email_pattern, text)
        phones = re.findall(phone_pattern, text)
        return {"emails": list(set(emails)), "phones": list(set(phones))}

    @staticmethod
    def extract_links(text):
        github = re.findall(r'github\.com/[a-zA-Z0-9\-_]+', text, re.IGNORECASE)
        linkedin = re.findall(r'linkedin\.com/in/[a-zA-Z0-9\-_]+', text, re.IGNORECASE)
        telegram = re.findall(r't\.me/[a-zA-Z0-9\-_]+|@\s*[a-zA-Z0-9\-_]{5,}', text, re.IGNORECASE)
        return {
            "github": [f"https://{g}" for g in github] if github else [],
            "linkedin": [f"https://{l}" for l in linkedin] if linkedin else [],
            "telegram": list(set(telegram)) if telegram else []
        }

    @staticmethod
    def contains_numbers_or_metrics(text):
        # Паттерны поиска оцифрованных результатов
        patterns = [
            r'\d+%', r'\d+\s*%', 
            r'\d+\s*(?:тыс|млн|млрд|руб|usd|\$|€|euro)', 
            r'(?:увеличил|сократил|вырос|ускорил|оптимизировал|внедрил|сэкономил|привлек)\s+\w*\s*\d+',
            r'\d+\s*(?:x|х)\s*(?:раз)?',
            r'(?:на|в)\s+\d+\s*(?:%|раз)'
        ]
        for p in patterns:
            if re.search(p, text, re.IGNORECASE):
                return True
        return False


class SkillMatcher:
    """Анализатор технологического стека и сопоставление с профессиями."""
    
    def __init__(self):
        self.tech_stacks = KnowledgeBase.TECH_STACKS
        self.soft_skills = KnowledgeBase.SOFT_SKILLS

    def find_skills(self, text):
        text_lower = text.lower()
        tokens = set(TextProcessor.tokenize(text))
        
        detected_hard = []
        detected_soft = []
        detected_profession = "Software Engineer"
        profession_scores = {prof: 0.0 for prof in self.tech_stacks}

        # Анализируем соответствие hard skills
        for prof, skills in self.tech_stacks.items():
            for skill in skills:
                skill_lower = skill.lower()
                if skill_lower in text_lower:
                    detected_hard.append(skill)
                    profession_scores[prof] += 1.5
                elif skill_lower in tokens:
                    detected_hard.append(skill)
                    profession_scores[prof] += 1.0

        # Поиск soft skills
        for soft in self.soft_skills:
            if soft in text_lower:
                detected_soft.append(soft.capitalize())

        detected_hard = list(set(detected_hard))
        detected_soft = list(set(detected_soft))

        # Определение доминирующей профессии
        best_prof = max(profession_scores, key=profession_scores.get)
        if profession_scores[best_prof] > 1.0:
            detected_profession = best_prof
        else:
            # Резервный поиск по названиям должностей в тексте
            for prof in self.tech_stacks:
                if prof.lower() in text_lower:
                    detected_profession = prof
                    break

        return {
            "profession": detected_profession,
            "hard_skills": detected_hard,
            "soft_skills": detected_soft
        }


# =====================================================================
# 3. АНАЛИТИЧЕСКИЕ ДВИЖКИ (АНАЛИЗ И ОЦЕНКА РЕЗЮМЕ)
# =====================================================================

class ResumeAnalyzer:
    """Основной парсер структуры резюме."""
    
    def __init__(self):
        self.matcher = SkillMatcher()

    def analyze(self, text, filename=""):
        if not text or len(text.strip()) < 50:
            raise ValueError("Предоставленный текст резюме слишком короткий.")

        contacts = TextProcessor.extract_contact_info(text)
        links = TextProcessor.extract_links(text)
        skill_profile = self.matcher.find_skills(text)
        
        # Оценка опыта работы в годах
        years_of_experience = self._estimate_experience(text)
        
        # Определение грейда кандидата
        level = "Junior"
        text_lower = text.lower()
        if any(kw in text_lower for kw in ["lead", "тимлид", "lead-разработчик"]):
            level = "Lead"
        elif any(kw in text_lower for kw in ["senior", "сеньор", "ведущий", "главный"]):
            level = "Senior"
        elif any(kw in text_lower for kw in ["middle", "мидл", "разработчик"]):
            if years_of_experience >= 1.5:
                level = "Middle"
        else:
            if years_of_experience >= 7.0:
                level = "Lead"
            elif years_of_experience >= 4.0:
                level = "Senior"
            elif years_of_experience >= 1.5:
                level = "Middle"

        # Определение наличия структурных блоков
        sections_found = []
        for sect, markers in KnowledgeBase.SECTION_MARKERS.items():
            for marker in markers:
                if marker in text_lower:
                    sections_found.append(sect)
                    break

        # Определение уровня образования
        education = "Не указано или курсы"
        edu_keywords = ["мгу", "мгту", "вшэ", "спбгу", "итмо", "университет", "university", "институт", "бакалавр", "магистр", "bachelor", "master"]
        for kw in edu_keywords:
            if kw in text_lower:
                if any(t in text_lower for t in ["техническ", "информацион", "компьютер", "итмо", "мгту"]):
                    education = "Высшее профильное/техническое"
                else:
                    education = "Высшее образование"
                break

        # Владение языками
        languages = ["Русский (Родной)"]
        lang_keywords = {
            "английский": "Английский", "english": "Английский",
            "немецкий": "Немецкий", "german": "Немецкий",
            "испанский": "Испанский", "spanish": "Испанский"
        }
        for kw, lang in lang_keywords.items():
            if kw in text_lower:
                level_match = re.search(rf'{kw}\s*[-–—]?\s*(a1|a2|b1|b2|c1|c2|intermediate|upper|fluent|native)', text_lower)
                if level_match:
                    languages.append(f"{lang} ({level_match.group(1).upper()})")
                else:
                    languages.append(f"{lang} (Уровень не указан)")
        languages = list(set(languages))

        # Сертификаты
        certificates = []
        cert_keywords = ["coursera", "udemy", "stepik", "яндекс", "практикум", "yandex", "geekbrains", "skillbox", "сертификат", "certificate"]
        for kw in cert_keywords:
            if kw in text_lower:
                certificates.append(kw.capitalize())
        certificates = list(set(certificates))

        has_projects = "projects" in sections_found or any(kw in text_lower for kw in ["портфолио", "portfolio", "мои проекты", "пет-проект"])
        has_achievements = any(kw in text_lower for kw in ["достижения", "achievements", "успешно", "оптимизировал", "реализовал", "ускорил"])
        has_metrics = TextProcessor.contains_numbers_or_metrics(text)

        return {
            "raw_text": text,
            "profession": skill_profile["profession"],
            "level": level,
            "hard_skills": skill_profile["hard_skills"],
            "soft_skills": skill_profile["soft_skills"],
            "experience_years": years_of_experience,
            "education": education,
            "languages": languages,
            "certificates": certificates,
            "contacts": contacts,
            "links": links,
            "sections_found": list(set(sections_found)),
            "has_projects": has_projects,
            "has_achievements": has_achievements,
            "has_metrics": has_metrics
        }

    def _estimate_experience(self, text):
        exp_patterns = [
            r'(\d+)\s*(?:год|года|лет)',
            r'(\d+)\s*(?:year|years)',
            r'опыт\s*работы\s*[-–—]?\s*(\d+)\s*(?:год|года|лет)',
            r'опыт\s*работы\s*(\d+)\s*(?:year|years)'
        ]
        years = 0.0
        for p in exp_patterns:
            matches = re.findall(p, text, re.IGNORECASE)
            if matches:
                val = max(float(m) for m in matches)
                if val > years:
                    years = val

        # Корректировка по месяцам
        month_matches = re.findall(r'(\d+)\s*(?:месяц|месяца|месяцев|month|months)', text, re.IGNORECASE)
        if month_matches:
            m_val = max(float(m) for m in month_matches)
            if years == 0:
                years = m_val / 12.0

        # Поиск по диапазонам дат (например, 2021-2025)
        date_matches = re.findall(r'(20\d{2})\s*[-–—]\s*(20\d{2}|н\.в\.|present)', text, re.IGNORECASE)
        if date_matches:
            est_years = 0.0
            for start, end in date_matches:
                start_yr = int(start)
                end_yr = 2026 if end.lower() in ["н.в.", "present"] else int(end)
                diff = max(0, end_yr - start_yr)
                est_years += diff
            if est_years > years:
                years = est_years

        return min(25.0, round(years, 1))


class HRAnalyzer:
    """Анализ сильных и слабых сторон, расчет скоринговых метрик."""
    
    @staticmethod
    def perform_deep_analysis(data):
        weaknesses = []
        strengths = []
        
        # Анализ сильных сторон
        if data["experience_years"] >= 3.0:
            strengths.append(f"Уверенный коммерческий опыт разработки ({data['experience_years']} лет).")
        elif data["experience_years"] > 0:
            strengths.append(f"Наличие базового коммерческого опыта в индустрии ({data['experience_years']} г.).")
            
        if len(data["hard_skills"]) >= 8:
            strengths.append(f"Сбалансированный и обширный технологический стек ({len(data['hard_skills'])} ключевых технологий).")
        
        if data["links"]["github"]:
            strengths.append("Предоставлена ссылка на профиль GitHub/GitLab (важно для технического скрининга).")
        
        if data["has_metrics"]:
            strengths.append("Опыт работы содержит оцифрованные показатели (метрики, проценты, KPI).")
        
        has_strong_english = any(any(lvl in l.lower() for lvl in ["b2", "c1", "c2", "upper", "fluent"]) for l in data["languages"])
        if has_strong_english:
            strengths.append("Хороший уровень владения английским языком (B2+).")

        if data["education"].startswith("Высшее профильное"):
            strengths.append("Наличие профильного технического образования.")

        if len(data["soft_skills"]) >= 4:
            strengths.append(f"Указаны важные гибкие навыки ({', '.join(data['soft_skills'][:3]).lower()}).")

        # Анализ недостатков и точек роста
        if not data["links"]["github"]:
            weaknesses.append("Отсутствует ссылка на GitHub/GitLab. Нанимающей команде сложнее оценить чистоту кода.")
            
        if not data["has_metrics"]:
            weaknesses.append("Опыт описан в виде перечисления обязанностей без указания конкретных результатов (KPI, метрик, цифр).")
            
        if data["experience_years"] == 0:
            weaknesses.append("Отсутствует подтвержденный коммерческий опыт в резюме.")
            
        if not any("английский" in l.lower() or "english" in l.lower() for l in data["languages"]):
            weaknesses.append("Не указан уровень владения английским языком.")
            
        if "skills" not in data["sections_found"]:
            weaknesses.append("Технологический стек размыт по тексту резюме и не оформлен отдельным аккуратным блоком.")
            
        if not data["has_projects"]:
            weaknesses.append("Отсутствует информация о Pet-проектах или личных разработках.")

        # Резервные заполнители
        if not weaknesses:
            weaknesses.append("Резюме хорошо сбалансировано, критических ошибок форматирования не найдено.")
        if not strengths:
            strengths.append("Контакты оформлены корректно, базовая структура резюме сохранена.")

        # Алгоритм расчета балла (максимум 10)
        score = 5.0
        score += min(1.5, len(data["hard_skills"]) * 0.15)
        
        if data["experience_years"] >= 5.0:
            score += 2.0
        elif data["experience_years"] >= 2.0:
            score += 1.5
        elif data["experience_years"] >= 1.0:
            score += 1.0
        else:
            score += 0.3
            
        if data["links"]["github"]:
            score += 1.0
        else:
            score -= 0.5
            
        if data["has_metrics"]:
            score += 1.0
        else:
            score -= 0.5

        if has_strong_english:
            score += 0.5
            
        score = max(1.0, min(10.0, round(score, 1)))

        # Вероятность прохождения HR-скрининга
        hr_pass = 40.0 + (score * 5.0)
        if data["links"]["github"]:
            hr_pass += 5.0
        if data["has_metrics"]:
            hr_pass += 10.0
        if not data["links"]["github"] and data["experience_years"] < 1.0:
            hr_pass -= 15.0
        hr_pass = max(15.0, min(98.0, round(hr_pass, 0)))

        # Вероятность прохождения технического интервью
        tech_pass = 35.0 + (len(data["hard_skills"]) * 2.5)
        if data["links"]["github"]:
            tech_pass += 15.0
        if data["experience_years"] >= 3.0:
            tech_pass += 15.0
        if data["experience_years"] < 1.0:
            tech_pass -= 15.0
        tech_pass = max(10.0, min(95.0, round(tech_pass, 0)))

        # Оценка конкурентоспособности
        if score >= 8.5:
            competitiveness = "Высокая"
        elif score >= 7.0:
            competitiveness = "Выше среднего"
        elif score >= 5.0:
            competitiveness = "Средняя"
        else:
            competitiveness = "Ниже среднего"

        return {
            "score": score,
            "hr_pass_prob": hr_pass,
            "tech_pass_prob": tech_pass,
            "competitiveness": competitiveness,
            "strengths": strengths,
            "weaknesses": weaknesses
        }


class RecommendationEngine:
    """Формирование персонализированных советов."""
    
    @staticmethod
    def generate_recommendations(data, hr_analysis):
        recs = []
        what_to_add = []
        weaknesses = hr_analysis["weaknesses"]
        
        if any("GitHub" in w for w in weaknesses):
            recs.append("Создай публичный репозиторий на GitHub. Опубликуй туда 1-2 проекта с чистым кодом и подробно оформленным файлом README.md.")
            what_to_add.append("Блок со ссылкой на GitHub в шапке резюме.")
            
        if any("метрики" in w or "результат" in w for w in weaknesses):
            recs.append("Перепиши описание опыта по формуле XYZ: «Достиг [X], что измеряется [Y], путем внедрения [Z]». Больше цифр!")
            what_to_add.append("Оцифрованные метрики: сокращение времени отклика, экономия бюджета, процент покрытия тестами.")
            
        if any("опыт" in w and "Отсутствует" in w for w in weaknesses):
            recs.append("Если у тебя нет коммерческого опыта, оформи учебные или Pet-проекты как фриланс или командную практику.")
            what_to_add.append("Участие в хакатонах, Open Source или командных симуляциях.")
            
        if any("английский" in w or "английского" in w for w in weaknesses):
            recs.append("Пройди любой онлайн-тест английского и укажи полученный уровень в резюме.")
            what_to_add.append("Раздел «Языки» с явным уровнем владения (например, English — B1).")

        if any("стек" in w or "skills" in w for w in weaknesses):
            recs.append("Сгруппируй хард-скиллы по категориям (Языки, Фреймворки, СУБД, Инструменты) вместо хаотичного перечисления.")
            what_to_add.append("Раздел «Технологический стек» на видном месте.")

        if not data["has_projects"]:
            recs.append("Добавь краткое описание архитектуры ключевых проектов, чтобы технические специалисты сразу видели твой уровень.")
            what_to_add.append("Подраздел «Проекты» с кратким описанием задач и стека.")

        # Индивидуальный совет по недостающим технологиям стека
        prof = data["profession"]
        known_stack = KnowledgeBase.TECH_STACKS.get(prof, [])
        missing_skills = [s for s in known_stack if s not in data["hard_skills"]]
        if missing_skills:
            recs.append(f"Для усиления позиции по направлению {prof} рекомендуется изучить: {', '.join(missing_skills[:3])}.")
            what_to_add.append(f"Инструменты: {', '.join(missing_skills[:2])}.")

        # Заглушки для обеспечения объема
        if len(recs) < 3:
            recs.append("Рекомендуется удалить из резюме лишнюю личную информацию (семейное положение, точный адрес, хобби).")
        if len(what_to_add) < 3:
            what_to_add.append("Дополнительные пройденные профессиональные курсы.")

        return {
            "recommendations": recs,
            "what_to_add": what_to_add
        }


# =====================================================================
# 4. ДВИЖОК ДИАЛОГА И ГЕНЕРАЦИИ СЕМАНТИЧЕСКИХ ОТВЕТОВ (ИИ-ЧАТ)
# =====================================================================

class IntentClassifier:
    """Анализатор намерений пользователя в диалоге."""
    
    @staticmethod
    def classify(text):
        text_lower = text.lower()
        
        intents = {
            "HOW_TO_IMPROVE": [
                "как улучшить", "исправить", "доработать", "ошибки", "слабые места", "что не так", 
                "что исправить", "как сделать лучше", "улучшение", "прокачать резюме", "совет по резюме",
                "improve", "how to improve", "mistakes", "fix"
            ],
            "SUITABILITY_FOR_ROLE": [
                "подойду ли", "шансы", "junior", "middle", "senior", "грейд", "уровень", "возьмут ли", 
                "подхожу ли", "соответствую", "могу ли претендовать", "на какую позицию", "какой грейд",
                "suitability", "role", "fit", "level"
            ],
            "NEXT_STEPS": [
                "что учить", "что изучать", "куда развиваться", "что подтянуть", "road map", "план обучения", 
                "какие технологии", "развитие", "вектор", "roadmap", "что дальше", "какой стек",
                "study next", "what to learn", "learn next"
            ],
            "DIPLOMA_IMPORTANCE": [
                "диплом", "высшее", "университет", "вуз", "образование", "корочка", "стоить ли добавлять", 
                "важен ли диплом", "нужно ли образование", "diploma", "university", "education"
            ],
            "INCREASE_CHANCES": [
                "как увеличить шансы", "как пройти hr", "как получить оффер", "сопроводительное письмо", 
                "больше откликов", "как выделиться", "конверсия", "приглашение на собеседование", "собес",
                "increase chances", "how to get offer", "interview"
            ],
            "GREETING": [
                "привет", "здравствуй", "добрый день", "добрый вечер", "салют", "hello", "hi", "hey"
            ]
        }

        scores = {intent: 0.0 for intent in intents}
        for intent, keywords in intents.items():
            for kw in keywords:
                if kw in text_lower:
                    scores[intent] += 2.0
                tokens = text_lower.split()
                for token in tokens:
                    if token == kw:
                        scores[intent] += 1.0

        best_intent = max(scores, key=scores.get)
        if scores[best_intent] >= 1.0:
            return best_intent
        return "CHITCHAT"


class ResponseGenerator:
    """Генератор контекстно-зависимых ответов в режиме чата."""
    
    def __init__(self):
        self.templates = KnowledgeBase.DYNAMIC_TEMPLATES

    def generate(self, intent, memory_data):
        analysis = memory_data.get("last_analysis")
        
        # Если резюме еще не было проанализировано, а пользователь спрашивает по теме
        if not analysis and intent in ["HOW_TO_IMPROVE", "SUITABILITY_FOR_ROLE", "NEXT_STEPS", "INCREASE_CHANCES"]:
            return (
                "💡 *Вижу, что ты еще не загрузил свое резюме!* Чтобы мои ответы были точными, "
                "отправь мне файл резюме (в формате PDF, DOCX или TXT). А пока отвечу в общих чертах:\n\n" 
                + self._generate_generic_fallback(intent)
            )

        if intent == "GREETING":
            greetings = [
                "Привет! Рад помочь тебе с карьерным треком. Задавай любой вопрос или пришли мне резюме для оценки! 🚀",
                "Приветствую! Готов обсудить твое резюме, навыки или процесс прохождения интервью. Спрашивай! 💼",
                "Привет! Давай сделаем твое резюме идеальным. Задавай вопросы, разберемся вместе. 🎯"
            ]
            return random.choice(greetings)

        elif intent == "HOW_TO_IMPROVE":
            opening = random.choice(self.templates["how_to_improve"]["openings"])
            closing = random.choice(self.templates["how_to_improve"]["closings"])
            
            recs = analysis["recommendations_data"]["recommendations"]
            points = [f"*{i}.* {rec}" for i, rec in enumerate(recs[:3], 1)]
            body = "\n\n".join(points)
            return f"{opening}\n\n{body}{closing}"

        elif intent == "SUITABILITY_FOR_ROLE":
            opening = random.choice(self.templates["junior_suitability"]["openings"])
            closing = random.choice(self.templates["junior_suitability"]["closings"])
            
            prof = analysis["profession"]
            level = analysis["level"]
            score = analysis["hr_analysis"]["score"]
            tech_prob = analysis["hr_analysis"]["tech_pass_prob"]
            hr_prob = analysis["hr_analysis"]["hr_pass_prob"]
            
            mid_section = (
                f"🎯 Твой стек распознан как **{prof}** уровня **{level}** (общий балл: {score}/10).\n\n"
                f"📈 Расчет вероятностей отбора:\n"
                f"• HR-скрининг: **{hr_prob}%**\n"
                f"• Техническое интервью: **{tech_prob}%**\n\n"
                f"При оценке твоих шансов:"
            )
            
            if analysis["experience_years"] < 1.0:
                advice = (
                    "\n1. Основная трудность — нулевой коммерческий опыт в резюме. Большинство HR-отсевов автоматизированы. "
                    "Нужно обязательно компенсировать этот пункт сильными пет-проектами на GitHub.\n"
                    "2. Навыков достаточно для старта, но обязательно укажи понимание баз данных и логирования (будет плюсом)."
                )
            else:
                advice = (
                    f"\n1. С твоим коммерческим опытом ({analysis['experience_years']} г.) ты выходишь за рамки "
                    f"классического джуна. Можно пробовать откликаться на крепкие Middle-роли.\n"
                    f"2. Фокусируйся на оцифровке результатов на прошлых местах работы, это сильно увеличит шансы."
                )
                
            return f"{opening}\n\n{mid_section}{advice}{closing}"

        elif intent == "NEXT_STEPS":
            opening = random.choice(self.templates["next_steps"]["openings"])
            closing = random.choice(self.templates["next_steps"]["closings"])
            
            prof = analysis["profession"]
            hard_skills = analysis["hard_skills"]
            roadmap_points = []
            
            known_stack = KnowledgeBase.TECH_STACKS.get(prof, [])
            missing = [s for s in known_stack if s not in hard_skills]
            
            if missing:
                roadmap_points.append(f"🛠 **Изучить недостающие компоненты из стандарта индустрии**: {', '.join(missing[:3])}.")
            else:
                roadmap_points.append("💎 **Погрузиться в архитектурные паттерны**: Твой стек развит отлично. Удели внимание Clean Architecture, SOLID и System Design.")

            roadmap_points.append("🧪 **Освоить автоматизированное тестирование**: Написание интеграционных и модульных тестов выделит твою работу среди других.")
            roadmap_points.append("📦 **Сконцентрироваться на CI/CD**: Попробуй настроить деплой своего проекта в облако с использованием Docker и GitHub Actions.")
            
            body = "\n\n".join([f"📍 {p}" for p in roadmap_points])
            return f"{opening}\n\n{body}{closing}"

        elif intent == "DIPLOMA_IMPORTANCE":
            opening = random.choice(self.templates["diploma_importance"]["openings"])
            closing = random.choice(self.templates["diploma_importance"]["closings"])
            
            edu = analysis["education"]
            if "Высшее профильное" in edu:
                body = (
                    "Твое профильное техническое образование — это хороший козырь. "
                    "В крупных финансовых организациях и госкорпорациях это требование часто является обязательным. "
                    "Но на собеседовании все равно будут спрашивать по архитектуре и коду."
                )
            else:
                body = (
                    f"Твое образование в резюме указано как: *«{edu}»*.\n"
                    f"Для большинства коммерческих IT-компаний профильный диплом давно отошел на второй план. "
                    f"Нанимающие менеджеры смотрят в первую очередь на пет-проекты и способность мыслить технически."
                )
                
            return f"{opening}\n\n{body}{closing}"

        elif intent == "INCREASE_CHANCES":
            opening = random.choice(self.templates["increase_chances"]["openings"])
            closing = random.choice(self.templates["increase_chances"]["closings"])
            
            recs = analysis["recommendations_data"]["what_to_add"]
            
            points = [
                "✍ **Пиши персонализированные сопроводительные письма**: Не отправляй резюме без текста. Напиши 3-4 предложения, почему твой опыт решает боли проекта.",
                f"🔍 **Добавь критические пункты в структуру**: {', '.join(recs[:2]).lower()}.",
                "📈 **Адаптируй ключевые слова**: Перед отправкой резюме проверяй, чтобы стек в описании вакансии совпадал с тем, что написано у тебя."
            ]
            
            body = "\n\n".join(points)
            return f"{opening}\n\n{body}{closing}"

        else:
            chitchats = [
                "Интересный карьерный кейс! В IT-индустрии важно уметь правильно презентовать себя. Сформулируй свой вопрос чуть конкретнее, и мы разберем его.",
                "С точки зрения HR-процессов, здесь важно соблюсти баланс. Напиши подробнее, с какой трудностью на интервью ты сталкиваешься чаще всего?",
                "Понимаю твои сомнения. Рынок сейчас динамичный. Самый рабочий способ проверить гипотезу — сделать 10 тестовых откликов и оценить конверсию."
            ]
            return random.choice(chitchats)

    def _generate_generic_fallback(self, intent):
        if intent == "HOW_TO_IMPROVE":
            return (
                "1. **Добавь оцифрованные метрики**: Покажи результаты в цифрах.\n"
                "2. **Оставь ссылку на GitHub**: Наличие кода повышает доверие.\n"
                "3. **Убери лишнее**: Не пиши личные хобби, не связанные с IT."
            )
        elif intent == "SUITABILITY_FOR_ROLE":
            return (
                "Для джуниора важно показать хорошее владение базой (Computer Science, алгоритмы, базы данных) "
                "и иметь оформленные пет-проекты с описанием архитектуры."
            )
        elif intent == "NEXT_STEPS":
            return (
                "Изучи основы Docker, напиши юнит-тесты на свой код и попробуй развернуть проект на виртуальном сервере (VPS)."
            )
        elif intent == "INCREASE_CHANCES":
            return (
                "Пиши сопроводительные письма и адаптируй ключевые слова под вакансию, чтобы обойти автоматические ATS-фильтры."
            )
        return ""


class ConversationMemory:
    """Управление контекстом и историей диалога для каждого пользователя."""
    
    def __init__(self):
        self.memories = {}

    def get(self, user_id):
        if user_id not in self.memories:
            self.memories[user_id] = {
                "last_analysis": None,
                "history": [],
                "state": "main_menu"
            }
        return self.memories[user_id]

    def reset_chat(self, user_id):
        mem = self.get(user_id)
        mem["history"] = []


# =====================================================================
# 5. ИНТЕГРАЦИОННЫЙ ОРКЕСТРАТОР (PSEUDOAI ENTRANCE)
# =====================================================================

class PseudoAI:
    """Главный координатор всех аналитических и генеративных модулей."""
    
    def __init__(self):
        self.analyzer = ResumeAnalyzer()
        self.memory = ConversationMemory()
        self.classifier = IntentClassifier()
        self.generator = ResponseGenerator()

    def analyze_resume(self, text, filename=""):
        # Извлекаем структуру текста
        parsed_data = self.analyzer.analyze(text, filename)
        # Рассчитываем метрики
        hr_analysis = HRAnalyzer.perform_deep_analysis(parsed_data)
        # Получаем рекомендации
        recs_data = RecommendationEngine.generate_recommendations(parsed_data, hr_analysis)

        return {
            "profession": parsed_data["profession"],
            "level": parsed_data["level"],
            "hard_skills": parsed_data["hard_skills"],
            "soft_skills": parsed_data["soft_skills"],
            "experience_years": parsed_data["experience_years"],
            "education": parsed_data["education"],
            "languages": parsed_data["languages"],
            "certificates": parsed_data["certificates"],
            "contacts": parsed_data["contacts"],
            "links": parsed_data["links"],
            "sections_found": parsed_data["sections_found"],
            "has_projects": parsed_data["has_projects"],
            "has_achievements": parsed_data["has_achievements"],
            "has_metrics": parsed_data["has_metrics"],
            "hr_analysis": hr_analysis,
            "recommendations_data": recs_data
        }

    def register_analysis_to_user(self, user_id, analysis):
        user_mem = self.memory.get(user_id)
        user_mem["last_analysis"] = analysis

    def chat(self, user_id, user_message):
        user_mem = self.memory.get(user_id)
        intent = self.classifier.classify(user_message)
        response_text = self.generator.generate(intent, user_mem)
        
        user_mem["history"].append({"role": "user", "text": user_message})
        user_mem["history"].append({"role": "assistant", "text": response_text})
        
        if len(user_mem["history"]) > 10:
            user_mem["history"] = user_mem["history"][-10:]
            
        return response_text


# =====================================================================
# 6. ИНТЕРФЕЙС И РАБОТА С TELEGRAM BOT API
# =====================================================================

# Безопасная очистка символов, ломающих Markdown-парсер Telegram
def clean_md(text):
    if not text:
        return ""
    return text.replace("*", "").replace("_", "").replace("`", "")


def build_analysis_report(analysis):
    """Сборка итогового читаемого отчета на основе расчетов HRAnalyzer."""
    hr = analysis["hr_analysis"]
    recs = analysis["recommendations_data"]
    
    hard_skills_str = ", ".join([clean_md(s) for s in analysis["hard_skills"]]) if analysis["hard_skills"] else "Не найдено коммерческих hard skills"
    soft_skills_str = ", ".join([clean_md(s) for s in analysis["soft_skills"]]) if analysis["soft_skills"] else "Не указаны софт-скиллы"
    langs_str = ", ".join([clean_md(l) for l in analysis["languages"]])
    certs_str = ", ".join([clean_md(c) for c in analysis["certificates"]]) if analysis["certificates"] else "Не найдено сертификатов"
    
    strengths_block = "\n".join([f"✅ {clean_md(s)}" for s in hr["strengths"]])
    weaknesses_block = "\n".join([f"⚠️ {clean_md(w)}" for w in hr["weaknesses"]])
    recs_block = "\n".join([f"💡 {clean_md(r)}" for r in recs["recommendations"][:4]])
    add_block = "\n".join([f"🚀 {clean_md(a)}" for a in recs["what_to_add"][:3]])

    report = (
        f"⭐ *Общая оценка профиля: {clean_md(analysis['profession'])} ({analysis['level']})*\n\n"
        f"📊 *Оценка резюме:* {hr['score']}/10\n"
        f"🎯 *Прохождение HR-скрининга:* {hr['hr_pass_prob']}%\n"
        f"💼 *Прохождение технического интервью:* {hr['tech_pass_prob']}%\n"
        f"📈 *Конкурентоспособность:* {hr['competitiveness']}\n\n"
        f"📝 *Краткая сводка:* \n"
        f"• *Коммерческий опыт:* {analysis['experience_years']} лет\n"
        f"• *Образование:* {clean_md(analysis['education'])}\n"
        f"• *Языки:* {langs_str}\n"
        f"• *Курсы:* {certs_str}\n\n"
        f"🛠 *Технологический стек (Hard Skills):*\n"
        f"_{hard_skills_str}_\n\n"
        f"🧠 *Гибкие навыки (Soft Skills):*\n"
        f"_{soft_skills_str}_\n\n"
        f"🔥 *Сильные стороны резюме:*\n"
        f"{strengths_block}\n\n"
        f"⚠️ *Выявленные недостатки:*\n"
        f"{weaknesses_block}\n\n"
        f"💡 *Рекомендации по доработке:*\n"
        f"{recs_block}\n\n"
        f"🚀 *Что обязательно добавить:*\n"
        f"{add_block}"
    )
    return report


# Инициализация оркестратора ИИ
ai = PseudoAI()

# ХАРДКОД ТОКЕНА КЛИЕНТА
TOKEN = "8822457151:AAEW49ZNqYqW7Yeg-skanhUyb90f1pLnerc"

bot = telebot.TeleBot(TOKEN)


# --- Разметка интерфейса (Клавиатуры) ---

def get_main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("📄 Анализ резюме"),
        types.KeyboardButton("💬 Чат с HR-ИИ"),
        types.KeyboardButton("📊 Мой статус"),
        types.KeyboardButton("⚙️ Инструкция")
    )
    return markup


def get_chat_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("❓ Как улучшить?"),
        types.KeyboardButton("💼 Шансы на Junior?"),
        types.KeyboardButton("💡 Что учить дальше?"),
        types.KeyboardButton("🔙 Выйти из чата")
    )
    return markup


def get_cancel_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    markup.add(types.KeyboardButton("🔙 Отмена"))
    return markup


# --- Симуляторы "Мышления" ИИ ---

def simulate_ai_processing(chat_id, filename):
    msg = bot.send_message(
        chat_id, 
        f"📥 *Файл {filename} получен.* Инициализирую локальный AI-движок...", 
        parse_mode="Markdown"
    )
    time.sleep(0.8)
    bot.edit_message_text(
        f"🔍 *Файл: {filename}*\n[1/4] Извлечение текстового слоя и структуры разделов...",
        chat_id, msg.message_id, parse_mode="Markdown"
    )
    time.sleep(1.0)
    bot.edit_message_text(
        f"🧠 *Файл: {filename}*\n[2/4] Сопоставление технологического стека и оценка опыта...",
        chat_id, msg.message_id, parse_mode="Markdown"
    )
    time.sleep(1.0)
    bot.edit_message_text(
        f"⚖️ *Файл: {filename}*\n[3/4] Поиск скрытых дефектов структуры и оценка метрик...",
        chat_id, msg.message_id, parse_mode="Markdown"
    )
    time.sleep(0.8)
    bot.edit_message_text(
        f"⭐ *Файл: {filename}*\n[4/4] Сборка итогового аналитического отчета...",
        chat_id, msg.message_id, parse_mode="Markdown"
    )
    time.sleep(0.5)
    bot.delete_message(chat_id, msg.message_id)


# --- Парсинг локальных файлов ---

def extract_text_from_pdf(file_bytes):
    try:
        reader = pypdf.PdfReader(BytesIO(file_bytes))
        text = ""
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text += t + "\n"
        return text
    except Exception as e:
        print(f"Ошибка парсинга PDF: {e}")
        return ""


def extract_text_from_docx(file_bytes):
    try:
        doc_obj = docx.Document(BytesIO(file_bytes))
        text = []
        for para in doc_obj.paragraphs:
            if para.text.strip():
                text.append(para.text)
        for table in doc_obj.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text.append(cell.text)
        return "\n".join(text)
    except Exception as e:
        print(f"Ошибка парсинга DOCX: {e}")
        return ""


def extract_text_from_txt(file_bytes):
    for encoding in ['utf-8', 'cp1251', 'latin-1']:
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return file_bytes.decode('utf-8', errors='ignore')


def handle_resume_text_extraction(message):
    chat_id = message.chat.id
    doc = message.document
    filename = doc.file_name
    file_ext = filename.split('.')[-1].lower() if '.' in filename else ''
    
    if file_ext not in ['pdf', 'docx', 'txt']:
        bot.send_message(
            chat_id, 
            "❌ *Неподдерживаемый формат файла!*\nОтправьте резюме в формате *PDF, DOCX или TXT*.",
            parse_mode="Markdown",
            reply_markup=get_cancel_keyboard()
        )
        return None, None

    file_info = bot.get_file(doc.file_id)
    downloaded_file = bot.download_file(file_info.file_path)
    
    text = ""
    if file_ext == 'txt':
        text = extract_text_from_txt(downloaded_file)
    elif file_ext == 'pdf':
        if pypdf is None:
            bot.send_message(
                chat_id,
                "⚠️ *Ошибка парсинга PDF:*\nНа сервере не установлен модуль `pypdf`.\n\n"
                "Пожалуйста, скопируйте и отправьте текст резюме простым сообщением, либо загрузите файл *.TXT*.",
                parse_mode="Markdown"
            )
            return None, None
        text = extract_text_from_pdf(downloaded_file)
    elif file_ext == 'docx':
        if docx is None:
            bot.send_message(
                chat_id,
                "⚠️ *Ошибка парсинга DOCX:*\nНа сервере не установлен модуль `python-docx`.\n\n"
                "Пожалуйста, скопируйте и отправьте текст резюме простым сообщением, либо загрузите файл *.TXT*.",
                parse_mode="Markdown"
            )
            return None, None
        text = extract_text_from_docx(downloaded_file)

    return text, filename


# --- Обработчики команд и сообщений Telegram ---

@bot.message_handler(commands=['start'])
def send_welcome(message):
    chat_id = message.chat.id
    user_mem = ai.memory.get(chat_id)
    user_mem["state"] = "main_menu"
    
    welcome_text = (
        "⭐ *Приветствую! Я твой персональный AI HR-консультант.* ⭐\n\n"
        "Я умею проводить глубокий беспристрастный аудит резюме, оценивать твои шансы на прохождение отборов "
        "и помогать в подготовке к сложным техническим вопросам.\n\n"
        "⚙️ *Вся логика анализа работает автономно, прямо внутри бота, без обращений к внешним сервисам.*\n\n"
        "Выбери интересующее действие ниже 👇"
    )
    bot.send_message(chat_id, welcome_text, parse_mode="Markdown", reply_markup=get_main_keyboard())


@bot.message_handler(func=lambda msg: msg.text == "⚙️ Инструкция")
def show_instructions(message):
    inst_text = (
        "📖 *Как работать с HR-ассистентом:*\n\n"
        "1️⃣ Нажми кнопку *📄 Анализ резюме* в меню.\n"
        "2️⃣ Отправь файл резюме (*PDF, DOCX или TXT*) либо скопируй и пришли его текст обычным сообщением.\n"
        "3️⃣ Подожди пару секунд, пока локальный движок выстраивает семантический анализ.\n"
        "4️⃣ Изучи отчет с подробным разбором метрик, сильных и слабых сторон.\n"
        "5️⃣ Переходи в *💬 Чат с HR-ИИ*, чтобы задать дополнительные вопросы о развитии карьеры."
    )
    bot.send_message(message.chat.id, inst_text, parse_mode="Markdown", reply_markup=get_main_keyboard())


@bot.message_handler(func=lambda msg: msg.text == "📊 Мой статус")
def show_status(message):
    chat_id = message.chat.id
    user_mem = ai.memory.get(chat_id)
    analysis = user_mem.get("last_analysis")
    
    if not analysis:
        bot.send_message(
            chat_id,
            "📭 *Анализ еще не проводился.*\n\n"
            "Загрузи резюме кнопкой *📄 Анализ резюме*, чтобы рассчитать метрики кандидата.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )
    else:
        hr = analysis["hr_analysis"]
        status_text = (
            f"📊 *Твой текущий статус кандидата:*\n\n"
            f"👤 *Профессия:* {clean_md(analysis['profession'])}\n"
            f"📈 *Грейд:* {analysis['level']}\n"
            f"⭐ *Рейтинг профиля:* {hr['score']}/10\n"
            f"🎯 *Прохождение HR:* {hr['hr_pass_prob']}%\n"
            f"💼 *Прохождение Тех-интервью:* {hr['tech_pass_prob']}%\n"
            f"🔥 *Конкурентоспособность:* {hr['competitiveness']}\n\n"
            f"💡 Ты можешь задать вопросы по улучшению показателей в *💬 Чат с HR-ИИ*!"
        )
        bot.send_message(chat_id, status_text, parse_mode="Markdown", reply_markup=get_main_keyboard())


@bot.message_handler(func=lambda msg: msg.text in ["📄 Анализ резюме", "🔙 Отмена"])
def start_resume_analysis(message):
    chat_id = message.chat.id
    user_mem = ai.memory.get(chat_id)
    user_mem["state"] = "waiting_for_resume"
    
    bot.send_message(
        chat_id,
        "📥 *Отправь мне файл твоего резюме.*\n\n"
        "Поддерживаемые форматы: `PDF`, `DOCX`, `TXT`.\n"
        "Или просто скопируй и пришли текст своего резюме следующим сообщением.",
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard()
    )


@bot.message_handler(func=lambda msg: msg.text == "💬 Чат с HR-ИИ")
def enter_chat(message):
    chat_id = message.chat.id
    user_mem = ai.memory.get(chat_id)
    user_mem["state"] = "chat_with_hr"
    
    analysis = user_mem.get("last_analysis")
    if analysis:
        chat_intro = (
            f"💬 *Режим диалога запущен!*\n\n"
            f"Я помню твои данные: **{clean_md(analysis['profession'])} ({analysis['level']})**.\n"
            f"Спрашивай меня обо всем, что касается твоей карьеры, или кликай по готовым кнопкам!"
        )
    else:
        chat_intro = (
            "💬 *Режим диалога запущен!*\n\n"
            "Ты еще не загружал резюме, но мы можем пообщаться на любые карьерные темы. "
            "Задавай свой вопрос или нажимай готовые кнопки!"
        )
        
    bot.send_message(chat_id, chat_intro, parse_mode="Markdown", reply_markup=get_chat_keyboard())


@bot.message_handler(func=lambda msg: msg.text == "🔙 Выйти из чата")
def exit_chat_handler(message):
    chat_id = message.chat.id
    user_mem = ai.memory.get(chat_id)
    user_mem["state"] = "main_menu"
    bot.send_message(
        chat_id, 
        "🚪 *Диалог завершен.* Возвращаемся в главное меню.", 
        parse_mode="Markdown", 
        reply_markup=get_main_keyboard()
    )


@bot.message_handler(content_types=['document'])
def handle_document_incoming(message):
    chat_id = message.chat.id
    user_mem = ai.memory.get(chat_id)
    
    # Принимаем документ в любом состоянии (для удобства пользователя)
    text, filename = handle_resume_text_extraction(message)
    if not text:
        return 
    
    try:
        simulate_ai_processing(chat_id, filename)
        analysis = ai.analyze_resume(text, filename)
        ai.register_analysis_to_user(chat_id, analysis)
        
        report = build_analysis_report(analysis)
        user_mem["state"] = "chat_with_hr"
        
        bot.send_message(chat_id, report, parse_mode="Markdown")
        bot.send_message(
            chat_id,
            "💬 *Аудит завершен!* Я автоматически перевел тебя в режим чата. "
            "Задай мне вопрос по своему резюме с помощью кнопок меню ниже 👇",
            parse_mode="Markdown",
            reply_markup=get_chat_keyboard()
        )
    except Exception as e:
        bot.send_message(
            chat_id,
            f"❌ *Произошла ошибка при разборе файла:* {str(e)}\n"
            "Попробуйте скопировать текст резюме в буфер обмена и прислать текстом.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )


@bot.message_handler(content_types=['text'])
def handle_text_incoming(message):
    chat_id = message.chat.id
    user_mem = ai.memory.get(chat_id)
    state = user_mem.get("state", "main_menu")
    user_text = message.text.strip()
    
    if user_text in ["🔙 Отмена", "🔙 Выйти из чата"]:
        return

    if state == "waiting_for_resume":
        if len(user_text) < 50:
            bot.send_message(
                chat_id,
                "⚠️ *Текст резюме выглядит слишком коротким!*\nПришлите более полное описание опыта работы и навыков.",
                parse_mode="Markdown",
                reply_markup=get_cancel_keyboard()
            )
            return
        
        # Симулируем обработку текста
        msg = bot.send_message(chat_id, "📥 *Текст получен.* Запускаю локальный HR-движок...", parse_mode="Markdown")
        time.sleep(0.8)
        bot.edit_message_text("🔍 [1/3] Извлечение разделов и ключевых слов...", chat_id, msg.message_id, parse_mode="Markdown")
        time.sleep(0.8)
        bot.edit_message_text("🧠 [2/3] Расчет HR-метрик соответствия...", chat_id, msg.message_id, parse_mode="Markdown")
        time.sleep(0.5)
        bot.delete_message(chat_id, msg.message_id)
        
        try:
            analysis = ai.analyze_resume(user_text, "Прямой ввод текста")
            ai.register_analysis_to_user(chat_id, analysis)
            report = build_analysis_report(analysis)
            
            user_mem["state"] = "chat_with_hr"
            bot.send_message(chat_id, report, parse_mode="Markdown")
            bot.send_message(
                chat_id,
                "💬 *Аудит завершен!* Я перевел тебя в режим чата. "
                "Задай мне вопрос по своему резюме с помощью кнопок меню ниже 👇",
                parse_mode="Markdown",
                reply_markup=get_chat_keyboard()
            )
        except Exception as e:
            bot.send_message(
                chat_id,
                f"❌ *Ошибка анализа текста:* {str(e)}",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard()
            )
            
    elif state == "chat_with_hr":
        # Маппинг быстрых кнопок в читаемые интенты
        mapped_text = user_text
        if user_text == "❓ Как улучшить?":
            mapped_text = "как улучшить резюме"
        elif user_text == "💼 Шансы на Junior?":
            mapped_text = "шансы на junior"
        elif user_text == "💡 Что учить дальше?":
            mapped_text = "что учить дальше"
        
        bot.send_chat_action(chat_id, 'typing')
        time.sleep(random.uniform(0.6, 1.2)) # Эффект размышления ИИ
        
        reply = ai.chat(chat_id, mapped_text)
        bot.send_message(chat_id, reply, parse_mode="Markdown", reply_markup=get_chat_keyboard())
        
    else:
        # Навигация в главном меню
        bot.send_message(
            chat_id,
            "🤖 *Я нахожусь в главном меню.*\n\n"
            "Чтобы запустить разбор резюме, нажми *📄 Анализ резюме*.\n"
            "Чтобы пообщаться с ИИ, нажми *💬 Чат с HR-ИИ*.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )


# =====================================================================
# 7. ТОЧКА ВХОДА ДЛЯ ЗАПУСКА
# =====================================================================

if __name__ == '__main__':
    # Выводим предупреждение, если вспомогательные пакеты отсутствуют
    missing = []
    if pypdf is None:
        missing.append("pypdf")
    if docx is None:
        missing.append("python-docx")
    
    if missing:
        print(f"⚠️ Внимание! Не установлены модули: {', '.join(missing)}.")
        print("Для полноценной поддержки PDF/DOCX выполните: pip install pypdf python-docx\n")
    else:
        print("✅ Все локальные библиотеки парсинга успешно импортированы.")
        
    print("🤖 Запуск локального ИИ-ассистента HR-AI Bot...")
    
    # Безопасный цикл для удержания бота в сети при сбоях сети
    while True:
        try:
            bot.polling(none_stop=True, interval=0, timeout=20)
        except Exception as network_error:
            print(f"📡 Ошибка подключения к серверам Telegram: {network_error}")
            time.sleep(5)
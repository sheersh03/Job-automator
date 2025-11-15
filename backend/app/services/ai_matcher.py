YOUR_SKILLS = [
    "java", "python", "node.js", "backend", "api", "microservices",
    "spring boot", "fastapi", "react", "full stack", "docker", "sql"
]

def ai_match(job_title: str, job_description: str = "", company: str = "") -> bool:
    text = f"{job_title} {job_description} {company}".lower()

    must_have = ["engineer", "developer", "software", "backend", "fullstack", "api"]
    if not any(word in text for word in must_have):
        return False

    score = 0
    for skill in YOUR_SKILLS:
        if skill.lower() in text:
            score += 1

    return score >= 2

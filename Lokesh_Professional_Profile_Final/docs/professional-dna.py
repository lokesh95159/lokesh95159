class AcademicResearcher:

    def __init__(self):

        self.name = "K. Lokesh"
        self.full_name = "Karanki Lokesh"

        self.designation = "Assistant Professor"

        self.department = "Computer Science and Engineering"

        self.institution = "MITS Deemed to be University"

        self.location = "Andhra Pradesh, India"

        self.education = {
            "Postgraduate": "M.Tech CSE - Artificial Intelligence (2026 recorded)",
            "Undergraduate": "B.Tech - Artificial Intelligence",
            "Diploma": "Civil Engineering"
        }

        self.research_interests = [
            "Artificial Intelligence",
            "Machine Learning",
            "Deep Learning",
            "Computer Vision",
            "Healthcare AI",
            "Natural Language Processing",
            "Explainable AI",
            "Intelligent Systems",
            "Audio and Video Deepfake Detection",
            "Multimodal Learning"
        ]

        self.programming_languages = [
            "Python",
            "Java",
            "JavaScript",
            "C",
            "SQL"
        ]

        self.professional_roles = [
            "Educator",
            "Researcher",
            "Student Mentor",
            "Project Guide",
            "Software Developer"
        ]

    def mission(self):
        return "Transforming Knowledge into Innovation"

    def vision(self):
        return "Building Intelligent Solutions for Society"

    def philosophy(self):
        return "There is no limit to think."


lokesh = AcademicResearcher()

print(lokesh.mission())
print(lokesh.vision())
print(lokesh.philosophy())

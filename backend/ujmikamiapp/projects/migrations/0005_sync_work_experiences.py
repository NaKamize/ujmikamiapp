from django.db import migrations


EXPERIENCES = [
    {
        'company': 'IXPERTA',
        'role': 'AI Specialist',
        'period': 'October 2026 – Present',
        'location': 'Brno, Czech Republic',
        'description': (
            'I specialize in AI solutions, focusing on integrating large language models '
            'and retrieval-augmented generation into practical applications. '
            'I work with Langfuse for managing and monitoring AI workflows, and I am deeply '
            'involved in prompt engineering to optimize model performance.'
        ),
        'current': True,
        'order': 1,
        'technologies': [
            'Python',
            'Langfuse',
            'LLMs',
            'RAG',
            'Prompt Engineering',
        ],
    },
    {
        'company': 'Honeywell',
        'role': 'Software Engineer I',
        'period': 'Jul 2024 – September 2026',
        'location': 'Brno, Czech Republic',
        'description': (
            'I work on system test suites for an onboarding maintenance system running '
            'on custom hardware. I utilize internal Python frameworks to verify behavior '
            'at the hardware level and support failure analysis and root cause investigation '
            'across both software and hardware.'
        ),
        'current': False,
        'order': 2,
        'technologies': ['Python', 'SQL', 'REST API', 'Linux', 'Testing'],
    },
    {
        'company': 'Anthology Inc.',
        'role': 'Software Developer Intern',
        'period': 'Apr 2023 – Apr 2024',
        'location': 'Brno, Czech Republic',
        'description': (
            'I worked on a cloud enterprise information system within Microsoft Azure. '
            'My main responsibilities included migrating legacy U-SQL jobs into PySpark '
            'and Databricks workflows, using SQL daily for data processing and validation, '
            'and supporting the backend data workflow implementation.'
        ),
        'current': False,
        'order': 3,
        'technologies': ['Python', 'PySpark', 'Databricks', 'Azure', 'SQL'],
    },
    {
        'company': 'Independent Research & Projects',
        'role': 'Graduate Researcher & Developer',
        'period': '2022 – Present',
        'location': 'Brno, Czech Republic',
        'description': (
            "I developed a Master's thesis on Computational Musicology that was recognized "
            'among the top student IT projects in Czechia and Slovakia in the IT SPY 2025 competition, '
            'and co-authored an international scientific publication on music grammar systems (EPTCS 422). '
            'In my free time, I continue to build personal software projects, including designing and '
            'developing a full-stack Personal Portfolio Platform using React, TypeScript, and Django REST.'
        ),
        'current': False,
        'order': 4,
        'technologies': [
            'Python',
            'React',
            'TypeScript',
            'Django REST',
            'Docker Compose',
            'Formal Grammars',
        ],
    },
]


def sync_work_experiences(apps, schema_editor):
    WorkExperience = apps.get_model('projects', 'WorkExperience')
    WorkExperienceTechnology = apps.get_model('projects', 'WorkExperienceTechnology')

    for data in EXPERIENCES:
        technologies = data['technologies']
        defaults = {key: value for key, value in data.items() if key != 'technologies'}
        experience = WorkExperience.objects.filter(company=data['company']).order_by('id').first()
        if experience is None:
            experience = WorkExperience.objects.create(**defaults)
        else:
            for field, value in defaults.items():
                setattr(experience, field, value)
            experience.save()

        experience.technologies.all().delete()
        WorkExperienceTechnology.objects.bulk_create(
            [
                WorkExperienceTechnology(experience=experience, label=technology)
                for technology in technologies
            ]
        )


class Migration(migrations.Migration):
    dependencies = [
        ('projects', '0004_aboutitem'),
    ]

    operations = [
        migrations.RunPython(sync_work_experiences, migrations.RunPython.noop),
    ]

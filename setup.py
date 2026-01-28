"""Setup configuration for skill-evaluation package."""
from setuptools import setup, find_packages

setup(
    name="skill-evaluation",
    version="0.1.0",
    author="Skill Evaluator Team",
    description="Automated skill quality evaluation tool with LLM-assisted scoring",
    packages=find_packages(exclude=["tests", "*.tests", "*.tests.*"]),
    install_requires=[
        "anthropic>=0.18.0",
        "pyyaml>=6.0",
        "click>=8.0",
        "rich>=13.0",
        "streamlit>=1.28.0",
        "jinja2>=3.1.0",
        "python-dateutil>=2.8.0",
    ],
    extras_require={
        "dev": [
            "mypy>=1.0.0",
            "pytest>=7.0.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "skill-eval=cli.main:cli",
        ]
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)

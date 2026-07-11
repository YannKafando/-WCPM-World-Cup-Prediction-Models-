from setuptools import setup, find_packages

setup(
    name="football-predictor",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "numpy",
        "pandas",
        "requests",
        "beautifulsoup4",
        "loguru",
        "matplotlib",
    ],
)

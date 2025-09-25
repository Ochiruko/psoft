#!/usr/bin/python3
# setup.py

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="psoft",
    version="0.1.0",
    author="Dylan Sommer",
    author_email="dylansommer96@gmail.com",
    description="A simple symlink manager for isolating build files",
    long_description=long_description,
    url="https://github.com/ochiruko/psoft",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX",
        "Topic :: System :: Filesystems",
        "Topic :: Utilities",
    ],
    python_requires=">=3.7",
    install_requires=['argcomplete'],
    entry_points={
        "console_scripts": [
            "psoft=psoft.main:main"
        ],
    },
    data_files=[
        # Installs the man page to the standard location
        ("/usr/share/man/man1", ["psoft.1"]),
    ],
)

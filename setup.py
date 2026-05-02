from setuptools import setup, find_packages

setup(
    name='apibench',
    version='1.0.0',
    description='轻量级API性能基准测试CLI工具',
    long_description=open('README.md', encoding='utf-8').read() if __import__('os').path.exists('README.md') else '',
    long_description_content_type='text/markdown',
    author='APIBench Contributors',
    license='MIT',
    python_requires='>=3.8',
    packages=find_packages(),
    package_dir={'': '.'},
    entry_points={
        'console_scripts': [
            'apibench=apibench.__main__:main',
        ],
    },
    extras_require={
        'rich': ['rich>=12.0.0'],
        'yaml': ['pyyaml>=6.0'],
        'full': ['rich>=12.0.0', 'pyyaml>=6.0'],
    },
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Topic :: Software Development :: Testing',
        'Topic :: System :: Networking',
    ],
)

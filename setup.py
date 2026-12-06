"""Lets older installers do an editable install; the metadata lives in pyproject.toml."""
import setuptools

if int(setuptools.__version__.split('.')[0]) < 61:
    # setuptools before 61 cannot read [project]; repeat the few fields an install needs.
    version = {}
    with open('src/agentic_model_editing/_version.py') as handle:
        exec(handle.read(), version)
    setuptools.setup(name='agentic-model-editing', version=version['__version__'], python_requires='>=3.9',
                     package_dir={'': 'src'}, packages=setuptools.find_packages('src'),
                     package_data={'agentic_model_editing': ['templates/*.txt', 'harness/prompts/*.txt']},
                     entry_points={'console_scripts': ['ame = agentic_model_editing.cli:main']})
else:
    setuptools.setup()

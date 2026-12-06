"""Compatibility with offline setuptools older than PEP 621."""
import setuptools
if int(setuptools.__version__.split('.')[0]) < 61:
    setuptools.setup(name='example-model-editing-plugin',version='0.1.0',packages=['mylab_ame'],
                     install_requires=['agentic-model-editing'],
                     entry_points={'agentic_model_editing.components':['mylab=mylab_ame']})
else:
    setuptools.setup()

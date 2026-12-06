# Keep extensions in your own files

```console
# tested
ame new tool lab.head
ame check lab_head.py
```

Use `ame run config.json --plugin lab_head.py`. Multiple `--plugin` flags are allowed. Set `AME_PLUGINS=lab_head.py,lab_package.module` to load files or importable modules for any command, including `describe` and `list`.

For an installable package, use this entry point in its `pyproject.toml`:

```toml
[project.entry-points."agentic_model_editing.components"]
mylab = "mylab_ame"
```

The module imports decorated functions when discovered. [examples/plugin_package](../examples/plugin_package/) includes one tool, problem, referee and controller, packaging metadata and four checker tests. Install it with `python -m pip install -e examples/plugin_package`. A contribution to the core repository is a last resort; a plugin does not need a fork.

```console
# tested
ame list tools --json
ame doctor
```

Discovery is transactional per import. A broken plugin loses its partial registrations, while built-ins remain available. `ame doctor` gives the source, exception and failing line. A duplicate name reports both definitions. File plugins load once per process; restart after editing a plugin. Python imports execute arbitrary plugin code: transactional registration does not undo other import side effects.

The entry-point group and environment prefix are defined once in `registry.py`. Schemas come from annotations and `Param`, not a second hand-maintained tool description. Returned measurements must be JSON values. Store large values in `session.store` and pass a `Ref` when repeating them would be inconvenient.

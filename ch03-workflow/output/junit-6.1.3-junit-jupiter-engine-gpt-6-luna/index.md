# junit-jupiter-engine

_Lens: beginner-tutorial_

This project implements the JUnit Jupiter test engine that plugs into the JUnit Platform to discover and run Jupiter tests. It builds a tree of test descriptors, executes each node with scoped state and lifecycle handling, and supports extensions, parameter resolution, and generated test invocations.


## Architecture

```mermaid
flowchart TD
    A0["JupiterTestEngine"]
    A1["JupiterConfiguration"]
    A2["DiscoverySelectorResolver"]
    A3["JupiterTestDescriptor"]
    A4["JupiterEngineExecutionContext"]
    A5["MutableExtensionRegistry"]
    A6["ExtensionContext"]
    A7["InterceptingExecutableInvoker"]
    A8["TemplateExecutor"]
    A0 -- "creates and consults" --> A1
    A0 -- "delegates discovery to" --> A2
    A0 -- "creates" --> A4
    A2 -- "resolves selectors into" --> A3
    A2 -- "uses for discovery rules" --> A1
    A3 -- "uses execution settings from" --> A1
    A3 -- "prepares and executes with" --> A4
    A4 -- "carries" --> A1
    A4 -- "carries" --> A5
    A4 -- "carries" --> A6
    A5 -- "inherits extensions from paren" --> A5
    A6 -- "exposes registered extensions " --> A5
    A7 -- "resolves parameters and interc" --> A5
    A7 -- "invokes executables within" --> A6
    A8 -- "executes invocations with" --> A4
    A8 -- "gets invocation providers from" --> A5
    A8 -- "creates invocation descriptors" --> A3
```

## Chapters

- [JupiterTestEngine](01_jupitertestengine.md)
- [JupiterConfiguration](02_jupiterconfiguration.md)
- [DiscoverySelectorResolver](03_discoveryselectorresolver.md)
- [JupiterTestDescriptor](04_jupitertestdescriptor.md)
- [JupiterEngineExecutionContext](05_jupiterengineexecutioncontext.md)
- [MutableExtensionRegistry](06_mutableextensionregistry.md)
- [ExtensionContext](07_extensioncontext.md)
- [InterceptingExecutableInvoker](08_interceptingexecutableinvoker.md)
- [TemplateExecutor](09_templateexecutor.md)
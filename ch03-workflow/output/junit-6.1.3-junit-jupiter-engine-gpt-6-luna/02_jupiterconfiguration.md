# Chapter 2: JupiterConfiguration

If two test runs contain the same tests, why might one run them concurrently while the other creates a fresh test object for every method? And who decides whether an extension is discovered automatically or a temporary directory is deleted afterward?

Those choices come from configuration. Jupiter keeps the rules for a run in one place so that discovery and execution can consult the same settings. Think of it as a control panel: its switches guide the run, while other parts of the engine decide what to do with each setting.

## One control panel for a run

The engine creates a configuration during discovery and attaches it to the root descriptor. As described in [JupiterTestEngine](01_jupitertestengine.md), that lets the engine and the work it coordinates share the same settings.

The setup has two layers:

```java
new CachingJupiterConfiguration(
    new DefaultJupiterConfiguration(parameters, outputDirectoryCreator, issueReporter));
```

`DefaultJupiterConfiguration` reads the platform’s configuration parameters and provides typed answers, such as an execution mode or lifecycle policy. `CachingJupiterConfiguration` wraps it so values can be cached as they are requested. It is like a control panel with a label reader behind it and a small notepad for answers already looked up.

The configuration does not perform every action itself. Instead, it provides answers to the parts of Jupiter that need them. For example, discovery uses configuration when applying ordering rules, while execution uses it to choose how tests may run. The discovery process is explored further in [DiscoverySelectorResolver](03_discoveryselectorresolver.md).

## Execution modes and instance lifecycle

Suppose you want tests to run concurrently, or you want a test class to use one instance across its methods. JupiterConfiguration supplies the defaults that guide those choices.

For example, parallel execution can be enabled with a platform configuration parameter:

```properties
junit.jupiter.execution.parallel.enabled=true
```

Parallel execution is disabled by default. When it is enabled, the engine uses the configuration to choose a parallel executor; otherwise, it uses its sequential default. The default execution mode for nodes is `SAME_THREAD`, while the default mode for classes falls back to the general execution mode unless separately configured.

Execution is not governed by that default alone. An `@Execution` annotation can specify a mode for a class or method, and descriptors determine how explicit settings and ancestor settings apply. The configuration supplies the fallback rule; the descriptors apply it to the test tree. That tree is described in [JupiterTestDescriptor](04_jupitertestdescriptor.md).

Test instance lifecycle is another fallback. By default, Jupiter uses `PER_METHOD`: each test method gets a fresh test instance. Configuration can change that default to `PER_CLASS`, which allows methods in a class to share one instance. This choice affects more than object creation: for example, a `PER_CLASS` class descriptor defaults its children to the same thread unless another rule changes the mode.

## Ordering and display names

Configuration can supply default method and class orderers. These are optional: if no configured orderer is provided, Jupiter’s normal default behavior applies. During discovery, ordering visitors consult the configuration and arrange the relevant descriptors. The configuration provides the rule, much like a list of sorting preferences; the discovery code does the sorting.

It can also provide a default display-name generator. If none is configured, Jupiter uses its standard generator. These defaults help keep the run’s presentation consistent without requiring every test class to specify its own choice.

## Extension detection and conditions

Extensions can be registered in several ways, including annotations and fields. JupiterConfiguration also controls whether extensions can be found automatically using Java’s service-loading mechanism.

Auto-detection is off by default. When enabled, the extension registry asks for the configured include and exclude filters before registering discovered extensions. By default, the include filter accepts all class names and the exclude filter excludes none. The registry is covered in [MutableExtensionRegistry](06_mutableextensionregistry.md).

Configuration also supplies a filter for execution conditions. That filter can exclude selected condition classes, allowing those conditions to be deactivated for a run. Other extension-related settings include whether Jupiter prints a thread dump when a timeout occurs and whether stored `AutoCloseable` objects are closed automatically.

## Temporary directories

Temporary-directory behavior is configured through defaults for cleanup, factory, and deletion strategy. By default, Jupiter uses the standard factory and deletion strategy, and the cleanup mode is `ALWAYS`.

The configuration provides suppliers for the factory and deletion strategy, so the corresponding default can be obtained when needed. The `TempDirectory` extension uses these settings when managing temporary directories. Think of the configuration as specifying the cleanup policy, while the extension handles the actual housekeeping.

## Raw parameters and run context

Not every setting has to be interpreted by JupiterConfiguration. It also makes raw configuration parameters available to other engine components. For example, an extension can ask its [ExtensionContext](07_extensioncontext.md) for a configuration parameter by key.

The configuration carries the platform’s output-directory creator as well, so contexts can create output directories for published files. In this way, the control panel contains both Jupiter-specific rules and useful tools supplied by the platform.

## Following a setting through the engine

Here’s a simplified view of how settings travel from the platform request to the parts of Jupiter that use them:

```mermaid
sequenceDiagram
    participant Request
    participant Engine
    participant Config
    participant Resolver
    participant Registry
    Request->>Engine: Provide parameters for the run
    Engine->>Config: Build shared configuration
    Engine->>Resolver: Discover tests using ordering rules
    Engine->>Config: Ask whether parallel execution is enabled
    Engine->>Registry: Apply extension detection settings
```

The diagram shows the main idea: configuration gathers the rules, and other components consult it at the point where those rules matter. It is not a separate test runner or a place where all work happens.

Now that you know what rules guide a run, the next question is how Jupiter turns a platform request into the right test tree. That is the job of [DiscoverySelectorResolver](03_discoveryselectorresolver.md).
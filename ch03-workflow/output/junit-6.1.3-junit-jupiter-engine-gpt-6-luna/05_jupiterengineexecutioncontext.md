# Chapter 5: JupiterEngineExecutionContext

When a test class begins running, where does Jupiter get the configuration, extensions, test instance, and failure tracker it needs? And when execution moves from the class to one of its methods, how does that method get its own state without losing the tools supplied by the engine?

Jupiter passes that state in a `JupiterEngineExecutionContext`. Think of it as a workbench moving down the test tree: each stage inherits the shared tools and adds the equipment it needs for its own work. The context is an internal execution object; it is distinct from the public `ExtensionContext` that extensions use to inspect a test and access its stores.

## The engine sets up the shared tools

As described in [JupiterTestEngine](01_jupitertestengine.md), the engine creates an execution context when it starts a run. It seeds the context with three pieces of run-wide state:

```java
new JupiterEngineExecutionContext(
    request.getEngineExecutionListener(),
    getJupiterConfiguration(request),
    new LauncherStoreFacade(request.getStore()));
```

The execution listener lets Jupiter report events to the platform. The configuration carries the run’s settings, covered in [JupiterConfiguration](02_jupiterconfiguration.md). The launcher store facade provides access to stores associated with the platform’s request and session.

At this point, the workbench has shared tools, but it does not yet have an extension registry or extension context. The engine-root descriptor prepares those in its `prepare` method:

```java
MutableExtensionRegistry registry =
    MutableExtensionRegistry.createRegistryWithDefaultExtensions(context.getConfiguration());
ExtensionContext extensionContext = new JupiterEngineExtensionContext(
    executionListener, this, context.getConfiguration(), registry,
    context.getLauncherStoreFacade());
```

It then adds them to a derived context:

```java
return context.extend()
    .withExtensionRegistry(registry)
    .withExtensionContext(extensionContext)
    .build();
```

That root extension context is the starting point for the hierarchy of extension contexts. The details of those contexts are covered in [ExtensionContext](07_extensioncontext.md); how the registry is populated and inherited is the subject of [MutableExtensionRegistry](06_mutableextensionregistry.md).

## Child nodes add scoped state

A descriptor’s `prepare` method can add state for its own scope. This is how the descriptor tree described in [JupiterTestDescriptor](04_jupitertestdescriptor.md) becomes a sequence of increasingly specific workbenches.

For example, a class descriptor creates a registry that inherits from its parent registry, then prepares a class-level extension context and a test-instance provider. It returns a context with those class-specific tools:

```java
return context.extend()
    .withTestInstancesProvider(testInstancesProvider)
    .withExtensionRegistry(registry)
    .withExtensionContext(extensionContext)
    .withThrowableCollector(throwableCollector)
    .build();
```

A test-method descriptor follows the same pattern: it derives a method-level registry and extension context, creates a throwable collector for the method’s work, and returns a context containing them. The method can then use the inherited test-instance provider to obtain the right test instance.

The builder is what makes this layering possible. Calling `extend()` starts with the current context’s state; the first `with...` call creates a shallow copy of that state, and `build()` wraps the resulting state in a new context. Fields not replaced by the builder remain inherited. This is not a deep copy of the objects stored in the context: for example, an inherited configuration remains the same configuration object. A child can replace the registry or extension context while keeping the shared listener and launcher store facade.

That distinction is useful: a child gets its own set of references, but it does not automatically duplicate every tool those references point to.

## What the context carries

The context’s accessors give descriptors a consistent way to reach the tools prepared for their scope:

- **Configuration and execution listener:** shared from the engine’s initial context.
- **Launcher store facade:** shared access to launcher-level stores.
- **Extension registry and extension context:** prepared at the engine root, then specialized as execution descends.
- **Test-instance provider:** prepared at class scope so method-level work can obtain the appropriate instance.
- **Throwable collector:** prepared by nodes that need to gather failures from their lifecycle work.

Some of these values are not available until a descriptor has prepared them. For example, the initial context has no extension registry yet. Calling an accessor before its value has been installed is an invalid step in the lifecycle.

The throwable collector acts like a designated tray for failures. Code can execute callbacks or methods through the collector, allowing Jupiter to keep track of exceptions and report them at the right point in node execution. Descriptors can also assert that the collector is empty before continuing. This helps lifecycle cleanup and failure handling proceed in an organized way instead of letting every exception immediately derail the whole run.

## Lifecycle flags track class setup

The context also tracks whether Jupiter attempted to run `BeforeAllCallback` extensions and `@BeforeAll` methods. A class descriptor sets these flags as it moves through its “before” lifecycle; later, its “after” lifecycle checks them to decide which cleanup actions to attempt.

These flags are deliberately separate from the cloned state used by the builder. They belong to the particular context wrapper and are not inherited by creating a child context. That keeps class-level lifecycle bookkeeping from accidentally becoming method-level bookkeeping.

## Closing a context closes its extension scope

When a node finishes, its cleanup can call `context.close()`. That closes the `ExtensionContext` currently held by that execution context, if it is closeable. Jupiter’s extension contexts manage hierarchical stores, so closing a context also gives its scope a chance to release stored resources. A failure while closing is wrapped in a `JUnitException`.

It matters that each descriptor prepares a new extension context for its own scope. As the base descriptor’s contract notes, using the parent extension context directly could let a child’s cleanup close a context that belongs to its parent. Creating a scoped context is like giving each workbench its own drawer: finishing a child’s task should not empty the parent’s drawers.

## Following the workbench down the tree

Here is the basic flow from the engine’s shared setup to node-specific state:

```mermaid
sequenceDiagram
    participant Request
    participant Engine
    participant Executor
    participant Node
    participant Context
    Request->>Engine: Provide the execution request
    Engine->>Context: Seed shared run tools
    Executor->>Node: Prepare the next node
    Node->>Context: Add state for this scope
    Executor->>Node: Run the node lifecycle
    Node->>Context: Collect lifecycle failures
    Context-->>Executor: Supply state and recorded outcome
```

The context does not discover tests or decide which node runs next. The engine creates it, descriptors extend it during preparation, and the hierarchical executor moves through the descriptor tree. In that role, it is the workbench passed between stages: shared tools stay available, while each scope gets the state it needs.

Now that you know how Jupiter carries execution state from parent to child, the next question is how the extension registries inside those contexts are built and inherited. That is the focus of [MutableExtensionRegistry](06_mutableextensionregistry.md).
# Chapter 7: ExtensionContext

When an extension runs before a test, how can it tell which test it is helping? And if it needs to remember something until cleanup, where can it keep that information without mixing it up with another test?

`ExtensionContext` answers both questions. Think of it as a visitor badge plus a labeled locker: the badge tells an extension where it is in the test run, and the locker gives it a place to keep data for that scope.

## A badge for the current place in the test tree

Jupiter builds a test tree during discovery, then prepares execution state as it moves through that tree. As described in [JupiterTestDescriptor](04_jupitertestdescriptor.md), the tree can contain an engine root, test classes, methods, and other nodes. Jupiter creates an `ExtensionContext` for the corresponding scope and passes it to extension callbacks.

The contexts form their own parent-child hierarchy. The engine context is at the root; class contexts sit beneath it; method contexts sit beneath their class context. Nested classes and generated invocations can add more specific contexts. This hierarchy follows the structure of the test execution, much like a set of nested folders.

An extension can walk that hierarchy:

```java
ExtensionContext parent = context.getParent().orElse(null);
ExtensionContext root = context.getRoot();
```

The root is useful when an extension needs to reach run-level state. A parent is useful when it needs to inspect a broader scope. The context also provides identifiers and names for the current node:

```java
String id = context.getUniqueId();
String name = context.getDisplayName();
Set<String> tags = context.getTags();
```

A method context can provide the test class and method. Those values are optional because they do not exist at every level: the engine root, for example, is not a test method. The `getRequired...` variants are convenient when the extension knows the value must be present; they fail if it is not.

Test-instance information is also conditional. An instance may not exist yet during an early lifecycle callback, and a per-method lifecycle can use a different instance for each test. Treat optional context values like fields on a visitor badge: check whether the field is filled in before relying on it.

## A locker for scoped data

An extension can use the context’s store to keep data between callbacks:

```java
class AuditExtension implements BeforeEachCallback, AfterEachCallback {
    private static final Namespace NAMESPACE = Namespace.create(AuditExtension.class);

    @Override
    public void beforeEach(ExtensionContext context) {
        context.getStore(NAMESPACE).put("started", true);
    }
```

Here the namespace acts like a label on the locker drawer. Using a namespace based on the extension class helps avoid collisions with data stored by other extensions.

The matching callback can read the value:

```java
    @Override
    public void afterEach(ExtensionContext context) {
        Boolean started = context.getStore(NAMESPACE).get("started", Boolean.class);
    }
}
```

Each context has its own scope in the hierarchy. A value stored at a class scope can be shared across that class’s child scopes, while a value stored at a method scope is intended for that method’s work. This is handy for keeping per-test timing data separate from state that belongs to a whole class.

A store can also manage resources. When Jupiter closes a context during cleanup, its scoped store gets a chance to close stored resources. By default, stored `AutoCloseable` values are closed automatically; configuration can change that behavior. This is like returning a locker key at the end of a visit and having the locker’s contents handled according to the run’s cleanup policy.

For data that should outlive one extension context, `ExtensionContext` also supports stores scoped to the execution request or launcher session. Those broader scopes are shared more widely, so choose them only when the data really needs that lifetime. They are like choosing a shared building cabinet instead of a drawer assigned to one room.

## Configuration and tags provide clues

The context gives extensions access to configuration parameters supplied for the run. An extension can check a parameter without needing to know how Jupiter’s configuration object is implemented:

```java
String mode = context.getConfigurationParameter("audit.mode")
        .orElse("standard");
```

It can also transform a parameter as it reads it—for example, parsing a string into a number. These are raw configuration values, distinct from Jupiter’s typed defaults and execution rules described in [JupiterConfiguration](02_jupiterconfiguration.md).

Tags help an extension decide how to handle the current node. For example, an extension might report additional details only for tests tagged `slow`. A method context’s tags include tags inherited from its parent class, so class-level tags can guide method-level behavior too. The context is reporting what applies at its place in the tree; it is not registering extensions or deciding which callbacks run. That toolbox is the responsibility of [MutableExtensionRegistry](06_mutableextensionregistry.md).

## Reporting and publishing files

Extensions can publish report entries through the context. The platform can then deliver those entries to reporting tools:

```java
context.publishReportEntry(Map.of(
        "test", context.getDisplayName(),
        "mode", mode));
```

The context can also publish files or directories. Jupiter creates an output directory for the current test node, runs the extension’s action there, and reports the resulting file to the platform. This gives extensions a supported route for attaching artifacts—such as logs or diagnostic data—to a test result.

The context also exposes the current execution mode and the extensions available in its scope. For extensions that need to invoke a method or constructor using Jupiter’s parameter resolution and interception support, it provides an `ExecutableInvoker`. That invocation path is explored in [InterceptingExecutableInvoker](08_interceptingexecutableinvoker.md).

## Following a context through execution

The context begins at the engine, then becomes more specific as execution descends the test tree:

```mermaid
sequenceDiagram
    participant Engine
    participant Class
    participant Method
    participant Extension
    participant Platform
    Engine->>Class: Prepare a class scope
    Class->>Method: Prepare a method scope
    Method->>Extension: Provide the current context
    Extension->>Extension: Read metadata and use scoped storage
    Extension->>Platform: Publish a report entry
```

The concrete contexts are created alongside the execution state. The engine creates the root context; class and method descriptors create child contexts as they prepare their work. This is related to, but distinct from, the internal `JupiterEngineExecutionContext` that carries engine state between descriptors. That internal workbench is covered in [JupiterEngineExecutionContext](05_jupiterengineexecutioncontext.md).

`ExtensionContext` is the extension-facing view of a particular place in the run: it provides relevant test information, scoped storage, configuration, tags, and reporting tools. Now that you know what extensions can learn from their context, the next chapter looks at how Jupiter intercepts method and constructor calls through [InterceptingExecutableInvoker](08_interceptingexecutableinvoker.md).
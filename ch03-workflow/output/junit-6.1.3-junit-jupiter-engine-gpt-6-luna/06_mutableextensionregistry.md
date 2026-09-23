# Chapter 6: MutableExtensionRegistry

When Jupiter reaches a test method, how does it know which callback to run, which `ParameterResolver` can supply an argument, or which interceptor can wrap the invocation? It needs a collection of extensions—and it needs the right collection for the current part of the test tree.

`MutableExtensionRegistry` is that collection. Think of it as a toolbox assembled at each project level: the engine supplies shared tools, a test class can add class-specific tools, and a method can add its own. A child toolbox inherits its parent’s tools and can add more without changing the parent.

## The first toolbox belongs to the engine

The engine starts with a context containing run-wide information. As described in [JupiterEngineExecutionContext](05_jupiterengineexecutioncontext.md), the engine descriptor prepares the root extension context and creates the first registry:

```java
MutableExtensionRegistry registry =
    MutableExtensionRegistry.createRegistryWithDefaultExtensions(
        context.getConfiguration());
```

This factory adds Jupiter’s default extensions. Among them are extensions for disabled conditions, timeouts, repeated tests, temporary directories, and built-in parameter types such as `TestInfo` and `TestReporter`.

It can also add extensions discovered through Java’s `ServiceLoader`. That happens only when extension auto-detection is enabled, and the configured include and exclude filters determine which discovered extensions are accepted. These are configuration choices supplied by [JupiterConfiguration](02_jupiterconfiguration.md). The default extensions are registered first; auto-detected extensions follow them.

The registry stores extensions; it does not run their callbacks by itself. Other parts of Jupiter ask it for extensions when they need them.

## Each level gets an inherited toolbox

When a class descriptor prepares to run, it creates a new registry from its parent and adds extensions declared for that class:

```java
MutableExtensionRegistry registry =
    MutableExtensionRegistry.createRegistryFrom(parentRegistry, extensionTypes);
```

The new registry starts with the parent’s registered extensions, then adds the class’s extension types. A method descriptor follows the same pattern, so it can inherit engine- and class-level extensions while adding method-specific ones. The descriptor lifecycle that prepares this state is covered in [JupiterTestDescriptor](04_jupitertestdescriptor.md).

The inheritance is a copy of the registry’s collection, not a deep copy of every extension object. In particular, a child registry can refer to the same inherited extension instances as its parent. But adding an extension to the child does not add it to the parent. The parent toolbox remains unchanged—like a shared supply cabinet that a project room can draw from without rewriting the cabinet’s inventory.

This gives extensions a useful scope:

- An engine-level extension can be available throughout the run.
- A class-level extension can be available to that class’s tests.
- A method-level extension can be limited to one method’s work.

The registry’s scope follows the descriptor and execution-context hierarchy. The engine’s root context holds the starting registry; class and method descriptors prepare more specific registries as execution moves down the tree.

## Where extensions come from

Jupiter can register extensions from several sources. For example, `@ExtendWith` can declare extension types on a class or method:

```java
@ExtendWith(AuditExtension.class)
class AccountTests {
    // Tests in this class can use the extension
}
```

A method can declare an additional extension for its own scope. Jupiter also supports extensions registered through fields and executable parameters. Class preparation handles sources such as class fields and constructor parameters; method preparation handles method-level declarations and parameters. Some lifecycle methods are represented internally by synthetic extensions, allowing them to take part in the same callback machinery.

The registry also supports extensions supplied as existing objects, rather than only as classes Jupiter must instantiate. For instance, `@RegisterExtension` fields can supply extension instances. An instance field cannot be read until Jupiter has created the test instance, so the registry can hold a late-initialized entry. Once the instance exists, Jupiter initializes that entry and the extension becomes available through the registry.

Registration order can matter because many extension callbacks run in registration order, while some operations deliberately use reverse order. For class fields, Jupiter applies `@Order` semantics when registering extensions. The registry preserves registration order when it provides matching extensions; the code that invokes them decides whether to use that order or reverse it.

## Looking up tools by the job they do

Extensions can implement different extension APIs. A single extension may serve more than one role, so the registry can be queried by type: “give me the parameter resolvers,” or “give me the invocation interceptors.”

Conceptually, a lookup works like choosing the right drawer in a toolbox:

```java
List<ParameterResolver> resolvers =
    registry.getExtensions(ParameterResolver.class);
```

The registry returns extensions matching the requested type. For parameter resolution, Jupiter checks which returned resolvers support a particular parameter. If none support it, or if multiple resolvers compete for the same parameter, the resolution code reports an error. The lookup is one step in that process, not the process itself.

Invocation follows a similar pattern. [InterceptingExecutableInvoker](08_interceptingexecutableinvoker.md) retrieves invocation interceptors from the registry and uses them when calling a test method or constructor. Likewise, [TemplateExecutor](09_templateexecutor.md) looks up template invocation providers and asks which ones support the current template.

So the registry is a catalog, not a dispatcher: it answers “which extensions are available for this role and scope?” The caller decides what to do with them.

## Avoiding repeated type registration

When Jupiter registers an extension by class, the registry checks whether that extension type is already registered in the current registry or an ancestor. If it is, that type-based registration is skipped. This helps prevent the same declarative extension type from being added again at every level.

That check is about registration by type; it should not be mistaken for a universal rule that all extension instances are deduplicated in every possible registration path. Some registrations provide an already-created object, and those paths have their own validation and behavior.

## Following the registry down the tree

Here is the basic journey from the engine’s defaults to an invocation that uses extensions:

```mermaid
sequenceDiagram
    participant Engine
    participant Class
    participant Method
    participant Registry
    participant Invoker
    Engine->>Registry: Create root toolbox with default extensions
    Class->>Registry: Create class toolbox inheriting parent tools
    Method->>Registry: Create method toolbox inheriting class tools
    Invoker->>Registry: Request extensions for the invocation
    Registry-->>Invoker: Provide matching extensions
```

The registry does not choose which descriptor runs next, create the test tree, or provide the public API extensions use to inspect the current test. It supplies scoped extensions to the code that needs them. The public `ExtensionContext` is a separate object: it gives extensions information about the current execution and access to scoped stores. That is the focus of [ExtensionContext](07_extensioncontext.md).

Now that you know how Jupiter assembles and looks up extensions at each scope, the next question is what information those extensions can access while they run. That’s the subject of [ExtensionContext](07_extensioncontext.md).
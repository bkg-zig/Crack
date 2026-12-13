# Chapter 4: JupiterTestDescriptor

When you ask an IDE to run one test method, how does Jupiter keep track of the method, its containing class, and the work each one needs to do? It needs a plan that the platform can inspect and execute.

That plan is a tree of descriptors. Think of it like a checklist made of folders and tasks: folders group related work, and each item has a name and identity so it can be found and reported. Jupiter’s descriptors also carry behavior for the execution lifecycle—not just a label saying what should run.

## A tree with identity

During discovery, the [DiscoverySelectorResolver](03_discoveryselectorresolver.md) adds descriptors beneath the engine’s root descriptor. The root is a `JupiterEngineDescriptor`; below it, the tree can contain class descriptors, method descriptors, and other kinds of nodes. The [JupiterTestEngine](01_jupitertestengine.md) hands that completed tree to the platform for execution.

Each descriptor has a unique ID, a display name, and optionally a source. The ID is like a set of shelf coordinates: its segments identify the engine and then the relevant class, method, or invocation. The display name is the human-readable label shown in reports and IDEs. A source provides a link back to something concrete, such as a Java class or method.

For example, a method descriptor is created with an ID based on its parent and a method segment:

```java
UniqueId methodId = parent.getUniqueId().append(
    TestMethodTestDescriptor.SEGMENT_TYPE,
    methodSegmentResolver.formatMethodSpecPart(method, testClass));
```

The parent ID keeps the method in its place in the tree; the method segment distinguishes it from its siblings. Unique IDs are also useful when a later request selects a specific node, as described in [DiscoverySelectorResolver](03_discoveryselectorresolver.md).

## Different nodes, different jobs

`JupiterTestDescriptor` is an abstract base class for many Jupiter nodes. It provides shared behavior, while concrete descriptor types represent particular kinds of work.

A class-based descriptor is a **container**: it groups work for a test class. A regular test method descriptor is a **test**: it represents an individual test. A test-factory or test-template descriptor is a container too, because it may produce child tests during execution. For example, a factory can create dynamic tests, while a template can create invocations through its providers. The details of template invocation generation are covered in [TemplateExecutor](09_templateexecutor.md).

The engine root is a descriptor as well, but it extends the platform’s `EngineDescriptor` directly rather than `JupiterTestDescriptor`. It supplies engine-level behavior, including the default execution mode and setup of the root extension context.

This is why a descriptor is more than a folder or task label: the kind of node determines what work it can contain and how it behaves.

## Metadata helps describe and schedule the work

Descriptors provide metadata the platform and Jupiter need to understand the tree.

- **Tags** help classify tests. A method descriptor combines its own tags with tags from its parent, so class-level tags apply to its methods too.
- **Sources** connect nodes to their origins. Class descriptors use class sources; method descriptors use method sources.
- **Display names** provide readable names, which can come from annotations or default naming rules.
- **Legacy reporting names** provide names for older reporting formats.

Descriptors also help determine scheduling. `JupiterTestDescriptor` resolves an execution mode from its own explicit setting, applicable ancestor settings, and finally a configured default. Class descriptors can establish a default for their children; for example, a `PER_CLASS` test instance lifecycle defaults child execution to the same thread unless another rule changes it. The configuration defaults that feed these decisions are described in [JupiterConfiguration](02_jupiterconfiguration.md).

Some descriptors also expose exclusive resources, such as resources declared with resource-lock annotations. Those resources give the hierarchical executor information it needs when coordinating work that must not overlap.

## Descriptors take part in execution

Once discovery is finished, the platform’s hierarchical executor visits the descriptor tree. Jupiter descriptors implement the platform’s `Node` lifecycle so each node can prepare its state and take part in execution.

The base class handles shared responsibilities, including checking execution conditions in `shouldBeSkipped`. A disabled condition can cause a node to be skipped instead of run. Each descriptor must implement `prepare`, which returns an execution context appropriate to that node. It may also provide lifecycle behavior such as `before`, `execute`, `after`, or cleanup. A regular method descriptor, for instance, coordinates the test method with its before-each and after-each work.

Preparation lets each node add the state it needs while preserving the state inherited from its parent. A class descriptor sets up class-level extension and test-instance support; a method descriptor prepares method-level state. The shared context passed through this process is explored in [JupiterEngineExecutionContext](05_jupiterengineexecutioncontext.md). Extension registration itself is covered in [MutableExtensionRegistry](06_mutableextensionregistry.md).

Some containers can register tests while execution is underway. A test factory, for example, creates descriptors for dynamic nodes and submits them to the executor. These children become part of the run even though they could not be fully listed during initial discovery.

## From discovered tree to running work

Here is the broad handoff. The resolver constructs the tree; later, the executor uses its nodes to perform the run.

```mermaid
sequenceDiagram
    participant Launcher
    participant Engine
    participant Resolver
    participant Tree
    participant Executor
    Launcher->>Engine: Request discovery for selected tests
    Engine->>Resolver: Resolve selectors into descriptors
    Resolver->>Tree: Add matching class and method nodes
    Launcher->>Engine: Start execution of the discovered tree
    Engine->>Executor: Run the descriptor hierarchy
    Executor->>Tree: Request node lifecycle work
    Tree-->>Executor: Provide node behavior and outcomes
    Executor-->>Launcher: Report execution results
```

The tree is both a map of what was discovered and a set of instructions for handling each node. That combination lets the platform report tests consistently while Jupiter applies the right behavior at engine, class, method, and invocation levels.

Now that the descriptors have a place in the tree and a role in execution, the next question is how they share run-specific state as the executor moves from parent to child. That is the focus of [JupiterEngineExecutionContext](05_jupiterengineexecutioncontext.md).
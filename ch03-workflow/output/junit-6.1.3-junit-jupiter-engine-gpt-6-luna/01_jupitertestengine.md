# Chapter 1: JupiterTestEngine

When you press **Run** in an IDE, how does the JUnit Platform know which tests understand Jupiter annotations, how to find them, and how to run them? The platform may have several test engines available, so something needs to receive the request and organize the right work.

That coordinator is `JupiterTestEngine`. Think of it as a theater manager: the platform brings a request for a show, and the manager finds the script, gathers the crew, and arranges the performance. The engine connects Jupiter tests to the JUnit Platform by coordinating discovery, configuration, and execution.

## How the platform finds the engine

The engine is registered as a service provider. In the module declaration, Jupiter tells the platform which class provides the `TestEngine` service:

```java
provides org.junit.platform.engine.TestEngine
        with org.junit.jupiter.engine.JupiterTestEngine;
```

This is like putting the theater manager’s name in the venue directory. The platform can locate the engine without knowing its implementation details in advance.

The engine also supplies identifying information. Its ID is `junit-jupiter`, and it reports `org.junit.jupiter` as its group ID and `junit-jupiter-engine` as its artifact ID. The ID is especially useful when a platform request should target a particular engine.

## Discovery: turning a request into a test tree

Before a performance, the theater manager needs to know which show was requested and which performers belong in it. Likewise, the platform gives the engine an `EngineDiscoveryRequest`: a bundle of selectors, filters, and configuration parameters describing what to look for.

The engine begins discovery by preparing an issue reporter and configuration:

```java
DiscoveryIssueReporter issueReporter = DiscoveryIssueReporter.deduplicating(
    DiscoveryIssueReporter.forwarding(discoveryRequest.getDiscoveryListener(), uniqueId));
JupiterConfiguration configuration = new CachingJupiterConfiguration(
    new DefaultJupiterConfiguration(discoveryRequest.getConfigurationParameters(),
        discoveryRequest.getOutputDirectoryCreator(), issueReporter));
```

The reporter forwards discovery issues to the platform while avoiding duplicate reports. The configuration gathers the settings the engine needs and caches values as they are read. You can explore its responsibilities in [JupiterConfiguration](02_jupiterconfiguration.md).

Next, the engine creates a root descriptor and asks the selector resolver to fill in the tree:

```java
JupiterEngineDescriptor engineDescriptor =
    new JupiterEngineDescriptor(uniqueId, configuration);
DiscoverySelectorResolver.resolveSelectors(
    discoveryRequest, engineDescriptor, issueReporter);
return engineDescriptor;
```

A descriptor is a platform-readable description of a test or container—not the test’s execution itself. The root descriptor represents the Jupiter engine; child descriptors represent things such as test classes and methods. The resolver matches the request’s selectors to those descriptors. It’s like the manager reading a booking and marking which rooms and performers are part of the show. The discovery process is covered in [DiscoverySelectorResolver](03_discoveryselectorresolver.md), and the descriptor tree in [JupiterTestDescriptor](04_jupitertestdescriptor.md).

## Execution: choosing how the show runs

Once discovery is complete, the platform sends an execution request. The engine gets the configuration from the root descriptor created during discovery. It then chooses an executor service.

```java
if (configuration.isParallelExecutionEnabled()) {
    return ParallelHierarchicalTestExecutorServiceFactory.create(
        new PrefixedConfigurationParameters(
            request.getConfigurationParameters(), Constants.PARALLEL_CONFIG_PREFIX));
}
return super.createExecutorService(request);
```

If parallel execution is enabled, the engine creates a parallel hierarchical executor and passes it the parallel-related configuration. Otherwise, it uses the hierarchical engine’s default executor. Think of this as deciding whether the theater runs one scene at a time or has multiple stages performing at once. The setting defaults to sequential execution; configuration details belong in [JupiterConfiguration](02_jupiterconfiguration.md).

The executor works through the descriptor tree using the platform’s hierarchical execution machinery. That machinery coordinates containers and tests, while Jupiter’s descriptors supply the behavior for their particular nodes. The engine itself is the manager, not the performer: it sets up the run and selects the execution machinery rather than directly invoking every test method.

## The execution context: a shared production kit

The engine also creates a `JupiterEngineExecutionContext` for the run:

```java
return new JupiterEngineExecutionContext(
    request.getEngineExecutionListener(),
    getJupiterConfiguration(request),
    new LauncherStoreFacade(request.getStore()));
```

This context carries shared tools: the execution listener for reporting events, the Jupiter configuration, and access to the launcher’s store. As execution moves down the tree, descriptors can extend the context with more specific state. It’s like a production kit passed from the manager to each stage crew, with each crew adding the tools it needs. The context’s structure is explored in [JupiterEngineExecutionContext](05_jupiterengineexecutioncontext.md).

The engine also supplies Jupiter’s throwable collector factory. In practical terms, this gives execution nodes a consistent way to collect and report failures rather than letting an exception abruptly interrupt the entire production.

## The overall handoff

Here’s the route from a platform request to the engine’s execution machinery:

```mermaid
sequenceDiagram
    participant Launcher
    participant Engine
    participant Resolver
    participant Executor
    Launcher->>Engine: Request discovery for selected tests
    Engine->>Resolver: Resolve selectors into descriptors
    Resolver-->>Engine: Return the discovered test tree
    Launcher->>Engine: Request execution of the discovered tree
    Engine->>Executor: Choose sequential or parallel execution
    Executor-->>Launcher: Report execution results
```

The picture is deliberately high-level: the platform delivers requests, the engine coordinates, and the executor does the hierarchical work. The manager gets the production moving, while the descriptor tree and execution context provide the structure and shared tools.

That is the engine’s role in a nutshell: receive platform requests, prepare discovery and execution, and choose an executor appropriate to the run. Next, we’ll look more closely at the settings that guide those decisions in [JupiterConfiguration](02_jupiterconfiguration.md).
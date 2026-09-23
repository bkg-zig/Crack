# Chapter 3: DiscoverySelectorResolver

If you ask an IDE to run just one method, how does Jupiter find that method—and make sure its containing class is part of the run? The request may name a class, a method, or a unique ID, but execution needs a tree of test descriptors. Jupiter’s discovery process is like a library search guide: it interprets the request, finds the matching books, and organizes them on the shelves before anyone starts reading.

## From request to resolver

The [JupiterTestEngine](01_jupitertestengine.md) creates a root descriptor and calls `DiscoverySelectorResolver.resolveSelectors(...)` during discovery. The resolver uses the platform’s `EngineDiscoveryRequestResolver` to connect selectors to matching Jupiter descriptors.

Its setup registers class-container handling, class and method resolvers, and a final visitor:

```java
EngineDiscoveryRequestResolver.<JupiterEngineDescriptor>builder()
    .addClassContainerSelectorResolverWithContext(...)
    .addSelectorResolver(ctx -> new ClassSelectorResolver(...))
    .addSelectorResolver(ctx -> new MethodSelectorResolver(...))
    .addTestDescriptorVisitor(ctx -> ...)
    .build();
```

Think of this as a library desk with several specialists: one recognizes class-level requests, another handles methods, and a final pass organizes and checks the books they found.

The engine’s call is short:

```java
DiscoverySelectorResolver.resolveSelectors(
    discoveryRequest, engineDescriptor, issueReporter);
```

The request supplies selectors and other discovery information. The root descriptor is the starting shelf, and the issue reporter is the route for discovery warnings and other issues. The resolver adds matching descriptors beneath that root; it does not execute tests. The resulting tree is the subject of [JupiterTestDescriptor](04_jupitertestdescriptor.md).

## Delegating class and method searches

A selector is a description of what the caller wants to find. For example, a platform request can select a Java class, a method, a nested class, an iteration, or a unique ID. Rather than handle every form in one large search routine, the resolver delegates matching to specialized resolvers.

`ClassSelectorResolver` handles class-oriented requests. It checks whether a class looks like a valid test class, and it can find nested test classes or follow class-related segments in a unique ID. Standalone classes are subject to the class-name filter; nested test classes are handled through their enclosing class structure. It can also offer expansion selectors for methods and nested classes, like a librarian opening a book’s table of contents to find relevant chapters.

`MethodSelectorResolver` handles method-oriented requests, including nested methods and unique IDs that lead to a method. It checks candidate methods against the supported method categories: ordinary tests, test factories, and test templates. If one method matches multiple competing categories, it reports a warning—for example, when a method has annotations that could make it both an ordinary test and a factory.

A method request can also target a particular iteration. In that case, the resolver passes the requested iteration indices along so that discovery can focus on those invocations. It is like asking the librarian not just for a book, but for a particular volume in a numbered series.

## Matches can include more than one descriptor

A class selector usually needs a class descriptor as well as relevant descendants. The resolver framework supports this by allowing a match to provide expansion selectors: follow-up searches that can discover the class’s methods and nested classes.

A direct method selection, by contrast, can lead straight to a method descriptor. Unique IDs act like shelf coordinates: their segments guide the resolvers through parent classes and down to a method or invocation. For dynamically generated descendants, descriptors can also retain filters so that a request for one ID or iteration does not accidentally include every generated child.

This distinction helps the search stay focused. A class request opens the right part of the library; a method or unique-ID request can point more precisely to a particular item.

## Ordering and validation after matching

Finding descriptors is not the last step. The resolver registers a visitor that applies class ordering and method ordering, then validates descriptors that implement `Validatable`.

The ordering visitors consult [JupiterConfiguration](02_jupiterconfiguration.md) for configured orderers. The configuration supplies the preferred sorting rules; the visitors apply them to the discovered tree, like arranging found books according to the library’s cataloging policy.

Validation can report discovery issues for problems noticed while descriptors were created. For example, class- and method-based descriptors validate items such as tags and display-name declarations. These checks do not run the test; they help identify issues while the tree is being prepared.

The overall path looks like this:

```mermaid
sequenceDiagram
    participant Launcher
    participant Engine
    participant Resolver
    participant Matchers
    participant Visitors
    Launcher->>Engine: Send selectors and discovery settings
    Engine->>Resolver: Resolve request against root descriptor
    Resolver->>Matchers: Match classes methods and unique IDs
    Matchers-->>Resolver: Add matching descriptors
    Resolver->>Visitors: Order and validate discovered descriptors
    Resolver-->>Engine: Return the discovered test tree
```

The resolver is the search guide, not the whole library system: the engine starts the search, specialized matchers find the requested material, and visitors organize and check the results. Once the tree is ready, the engine can hand it to the platform’s execution machinery, as described in [JupiterTestEngine](01_jupitertestengine.md).

Now that discovery has found and organized the right descriptors, the next question is what those descriptors contain and how they participate in execution. That is the focus of [JupiterTestDescriptor](04_jupitertestdescriptor.md).
# Chapter 9: TemplateExecutor

Suppose one test method should run once for every recipe variation: plain dough, seeded dough, and gluten-free dough. How does Jupiter turn that one method into three separately reported tests?

The short answer is that providers supply invocation contexts, and `TemplateExecutor` turns those contexts into test descriptors and submits them for execution. Think of it as a recipe multiplier: providers bring the variations, and the executor prepares each one as a separate serving.

## A template starts as a container

A test template method is discovered as a container, not as an individual test. As described in [JupiterTestDescriptor](04_jupitertestdescriptor.md), containers can have child descriptors. In this case, the children are generated while the template runs, rather than all being known during discovery.

`TestTemplateTestDescriptor` is the container for a method annotated with `@TestTemplate`. During preparation, it builds a method-scoped extension registry and a template extension context. The registry inherits available extensions and adds those registered for the template method; see [MutableExtensionRegistry](06_mutableextensionregistry.md). The extension context supplies information about the template’s place in the run, as explained in [ExtensionContext](07_extensioncontext.md).

When the template container executes, it delegates the work:

```java
new TestTemplateExecutor().execute(context, dynamicTestExecutor);
```

The `dynamicTestExecutor` is the route for submitting children created during execution. The template descriptor is using the platform’s execution machinery to add work to the run, not directly calling the test method itself. That separation is part of the descriptor lifecycle described in [JupiterTestDescriptor](04_jupitertestdescriptor.md).

## Find providers that support this template

A provider is an extension that knows how to supply contexts for a template. For method templates, Jupiter uses `TestTemplateInvocationContextProvider`. The executor first asks the current extension registry for providers of the relevant type, then keeps only those that say they support this template.

```java
List<P> providers = extensionRegistry.stream(providerType)
        .filter(provider -> supports(provider, extensionContext))
        .toList();
return Preconditions.notEmpty(providers, this::getNoRegisteredProviderErrorMessage);
```

The registry is like a catalog of extensions available in this scope. `TemplateExecutor` chooses which entries are relevant by calling `supports`; the registry itself does not decide which provider should handle the template.

If no provider supports the template, execution fails with a template-specific error. For a method template, the message explains that at least one supporting `TestTemplateInvocationContextProvider` must be registered. A provider being present is not enough: it must also support the current template.

`TestTemplateTestDescriptor` supplies these provider-specific details to its `TemplateExecutor` subclass:

- It checks support with `supportsTestTemplate`.
- It asks for contexts with `provideTestTemplateInvocationContexts`.
- It checks whether an empty result is allowed with `mayReturnZeroTestTemplateInvocationContexts`.

That subclass is the adapter between the general-purpose executor and the method-template provider API.

## Turn contexts into invocation descriptors

Once a provider is selected, the executor asks it for a stream of invocation contexts. Each context represents one variation supplied by that provider. The executor maintains one counter across all supporting providers, so the invocation numbers continue rather than restarting for each provider.

```java
Stream<? extends C> stream = provideContexts(provider, extensionContext);
stream.forEach(invocationContext -> createInvocationTestDescriptor(
        invocationContext, invocationIndex.incrementAndGet())
        .ifPresent(testDescriptor -> execute(dynamicTestExecutor, testDescriptor)));
```

For each context, the executor creates a unique ID and asks the template-specific subclass to create the matching invocation descriptor. In a method template, those IDs use the `test-template-invocation` segment and values such as `#1` and `#2`.

The descriptor carries the invocation context forward to the work that will run that variation. It is more than a counter or display label: it gives Jupiter a distinct node in the test tree for the invocation. The invocation descriptor then participates in execution like other test descriptors.

Before submitting a descriptor, the executor checks a dynamic descendant filter:

```java
if (dynamicDescendantFilter.test(invocationUniqueId, index - 1)) {
    return Optional.of(createInvocationTestDescriptor(
            invocationUniqueId, invocationContext, index));
}
```

This lets a run include only selected invocations—for example, when a request targets a particular iteration. The index passed to the filter is zero-based, even though the descriptor number is one-based. This connects to the iteration selectors handled during discovery by [DiscoverySelectorResolver](03_discoveryselectorresolver.md).

Filtering does not make the provider renumber its contexts. The counter advances as contexts are received, so an included invocation retains its position in the provider’s sequence.

## Empty results and stream cleanup

A provider can sometimes produce no contexts. The executor checks each provider separately: if it produced none, Jupiter asks whether that provider allows zero contexts. If not, execution fails with an error explaining that the provider returned no invocation contexts and may need to override its zero-context policy.

This check is about what the provider supplied, not how many descriptors survived filtering. A provider that produced contexts has supplied work even if a filter excludes those invocations.

Providers return streams, which may need cleanup after consumption. The executor closes each stream after processing it. If processing fails, it attempts to close the stream before propagating the original failure; it avoids letting a `TemplateInvocationValidationException` from that close operation mask that failure.

The executor’s responsibilities are focused: it finds supporting providers, consumes their contexts, creates descriptors, applies descendant filtering, and submits the resulting work. The actual invocation lifecycle and executable calls belong elsewhere. For example, method calls and parameter resolution are centralized in [InterceptingExecutableInvoker](08_interceptingexecutableinvoker.md), while the internal state passed among descriptors is carried by [JupiterEngineExecutionContext](05_jupiterengineexecutioncontext.md).

## Following one template

```mermaid
sequenceDiagram
    participant Template as Template
    participant Registry as Registry
    participant Provider as Provider
    participant Invocation as Invocation
    participant Executor as Executor
    Template->>Registry: Find providers registered for this template
    Registry-->>Template: Return providers in the current scope
    Template->>Provider: Check whether the provider supports the template
    Template->>Provider: Request invocation contexts
    Provider-->>Template: Supply a stream of variations
    Template->>Invocation: Create a descriptor for each allowed variation
    Template->>Executor: Submit each invocation descriptor
    Executor->>Invocation: Run the invocation lifecycle
```

The recipe multiplier is the key idea: one template can yield several invocation descriptors, each with its own identity and context. Providers supply the variations; `TemplateExecutor` turns them into work the hierarchical executor can run and report.

That completes this nine-chapter tour of Jupiter’s engine internals. A natural next step is to write a `TestTemplateInvocationContextProvider` of your own and follow its contexts all the way to the individual test results.
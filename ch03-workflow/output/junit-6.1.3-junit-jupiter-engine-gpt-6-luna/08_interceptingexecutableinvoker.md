# Chapter 8: InterceptingExecutableInvoker

When Jupiter is ready to call a test method, where do its arguments come from—and how can an extension wrap that call without every test descriptor implementing its own interception logic?

Jupiter handles both questions in one place: `InterceptingExecutableInvoker`. Picture a stage manager who gathers the props for a scene, then gives approved observers a chance to wrap the performance. Here, the “props” are resolved method or constructor arguments, and the observers are registered invocation interceptors.

The invoker is an internal engine utility. It is distinct from the public `ExecutableInvoker` that an extension can obtain from its [ExtensionContext](07_extensioncontext.md). Both relate to invoking executables, but this chapter focuses on the engine’s central mechanism.

## First, gather the arguments

A Java method or constructor is an `Executable`. Before Jupiter can call one, it needs values for its parameters. The invoker delegates that work to `ParameterResolutionUtils`, which checks the available `ParameterResolver` extensions from the current [MutableExtensionRegistry](06_mutableextensionregistry.md).

For each parameter, Jupiter asks registered resolvers whether they support it. The parameter gets a value only when exactly one resolver supports it. No matching resolver, or multiple competing resolvers, results in a `ParameterResolutionException`. Jupiter also checks that the resolved value can be assigned to the parameter type; for example, a resolver cannot supply `null` for a primitive parameter.

A resolver receives a `ParameterContext` describing the parameter and an `ExtensionContext` for the current scope. That context tells it where in the test run the resolution is happening, as described in [ExtensionContext](07_extensioncontext.md).

Constructors for non-static inner classes have one extra prop: the enclosing class instance. Jupiter places that outer instance in the first constructor argument position, then resolves the remaining parameters through resolvers. For a top-level class or a static nested class, there is no outer instance to supply.

## Then, let interceptors wrap the call

Once the arguments are ready, the invoker creates an invocation object and passes it through an `InvocationInterceptorChain`. Each interceptor can wrap the invocation, much like an observer stepping into the scene around the main performance. The chain then reaches the reflective call unless an interceptor changes how the invocation proceeds.

The invoker does not decide which interceptor callback applies. The caller supplies that choice as a `ReflectiveInterceptorCall`. For example, a test method uses `interceptTestMethod`, while a test-class constructor uses `interceptTestClassConstructor`. This lets one invocation mechanism serve several kinds of calls.

Here is the shape of a method invocation:

```java
Object[] arguments = resolveParameters(
    method, optionalTarget, extensionContext, extensionRegistry);
MethodInvocation<T> invocation =
    new MethodInvocation<>(method, optionalTarget, arguments);
return invoke(invocation, invocation, extensionContext,
    extensionRegistry, interceptorCall);
```

The same `MethodInvocation` represents both the invocation that can be proceeded with and the reflective context describing the method and its arguments. The final call sends it through the interceptor chain using the callback selected by the caller.

Constructors follow a similar route, but their invocation context is a `ConstructorInvocation`. In both cases, parameter resolution happens before the interceptor chain wraps the call.

## One mechanism, many callers

Test descriptors call the invoker at the appropriate moment in their lifecycle. For example, a regular test method descriptor invokes the test method with `InvocationInterceptor::interceptTestMethod`. The class descriptor uses it for the test-class constructor and lifecycle methods such as `@BeforeAll`. A test-factory descriptor uses it to call a factory method and capture its return value.

A void method gets a small adapter: it uses the same method invocation path but represents the result as `null`. That way, void lifecycle methods and value-returning factory methods can share the central machinery without making every caller handle reflection, parameter resolution, and interception separately.

The invoker is not responsible for the whole test lifecycle. Descriptors decide *when* to call a method, which interceptor callback to use, and how to handle failures afterward. For instance, the regular test descriptor runs its before-each work before invoking the test and handles test execution exceptions around that call. See [JupiterTestDescriptor](04_jupitertestdescriptor.md) for the broader descriptor lifecycle.

## Constructors get the same treatment

Test instances must exist before many test methods can run. When Jupiter creates one using a constructor, the class descriptor calls the invoker with the constructor, any required outer instance, the extension context supplier, and the class’s registry:

```java
return executableInvoker.invoke(constructor, outerInstance,
    extensionContext, registry,
    InvocationInterceptor::interceptTestClassConstructor);
```

This gives constructor parameters access to registered resolvers and allows invocation interceptors to wrap construction. Jupiter can therefore apply a consistent pattern to creating the performer as well as calling the performer’s methods.

For constructors, the context is supplied through an `ExtensionContextSupplier`, rather than as one fixed context. That lets Jupiter provide the appropriate extension context for the extension involved in the operation. Method calls can use a direct `ExtensionContext` when the current scope already provides the context they need.

## The public extension-facing route

An extension may sometimes need to invoke an executable itself. The public `ExtensionContext` provides an `ExecutableInvoker` for that purpose. Jupiter creates that public-facing invoker alongside the context, using the context’s extension registry. It is a supported entry point for extensions; the engine’s `InterceptingExecutableInvoker` is the lower-level mechanism used to centralize executable invocation inside Jupiter.

That distinction keeps the backstage machinery backstage. Extensions use the API exposed by their context, while descriptors and engine components coordinate the internal invocation path.

## Following one call

Here is the simplified route from a descriptor to a reflective method or constructor call:

```mermaid
sequenceDiagram
    participant Caller
    participant Invoker
    participant Extensions
    participant Chain
    participant Target
    Caller->>Invoker: Supply executable and invocation details
    Invoker->>Extensions: Find resolvers for each parameter
    Extensions-->>Invoker: Provide resolved argument values
    Invoker->>Chain: Pass invocation through interceptors
    Chain->>Target: Proceed with the reflective call
    Target-->>Chain: Return result or failure
    Chain-->>Caller: Deliver invocation outcome
```

The invoker acts like the stage manager: it gathers arguments, arranges the interceptor handoff, and centralizes the actual invocation path. The descriptors still choose the scene and its timing, while the registry supplies the extensions available for that scope.

Now that you’ve seen how Jupiter resolves arguments and wraps executable calls, the next question is how it creates and runs the individual invocations of a test template. That is the job of [TemplateExecutor](09_templateexecutor.md).
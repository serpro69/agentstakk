# Java interoperability and JVM compatibility

## Java values entering Kotlin

Check the Java declaration, nullability annotations, compiler settings and documented behavior. An unannotated reference can appear as a [platform type](https://kotlinlang.org/docs/java-interop.html#null-safety-and-platform-types). Dereferencing it or assigning it to a non-null Kotlin type can fail at runtime.

Treat a possibly absent Java result as nullable in the receiving Kotlin code. Handle absence before dereferencing and preserve valid empty or blank values when the contract distinguishes them. If null violates the contract, surface the violation at the boundary. Exercise both present and absent returns against the Java API.

## Kotlin exposed to Java

Inspect existing Java call sites and the [Java-visible API](https://kotlinlang.org/docs/java-to-kotlin-interop.html). Preserve the owning class, method names, static or instance access, overloads, parameter and return types, nullability and declared exceptions that callers rely on. Moving a top-level function between files can change its generated owner. A Kotlin default argument alone does not guarantee the previous JVM signature survives.

Compile affected Java and Kotlin callers with the project's [configured toolchain and JVM targets](https://kotlinlang.org/docs/gradle-configure-project.html). Check new JDK APIs against the minimum runtime. For published binaries use the project's compatibility checks too, since recompiling callers can hide a missing method in the old signature.

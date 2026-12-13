plugins {
    java
}

repositories {
    mavenCentral()
}

testing {
    suites {
        register<JvmTestSuite>("contractTest") {
            useJUnitJupiter()
        }
    }
}

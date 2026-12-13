plugins {
    kotlin("jvm") version "2.5.0"
    java
}

repositories {
    mavenCentral()
}

testing {
    suites {
        register<JvmTestSuite>("contractTest") {
            useJUnitJupiter()
            dependencies {
                implementation(project())
            }
        }
    }
}

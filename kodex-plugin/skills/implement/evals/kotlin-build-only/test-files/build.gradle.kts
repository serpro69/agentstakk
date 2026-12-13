plugins {
    java
}

repositories {
    mavenCentral()
    maven {
        url = uri("https://repo.example.org/legacy")
    }
}

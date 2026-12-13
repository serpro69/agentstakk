plugins {
    kotlin("multiplatform") version "2.5.0"
}

repositories {
    mavenCentral()
}

kotlin {
    jvm()
    js {
        nodejs()
    }
    linuxX64()

    applyDefaultHierarchyTemplate()
    sourceSets {
        commonTest.dependencies {
            implementation(kotlin("test"))
        }

        val clientMain by creating {
            dependsOn(commonMain.get())
        }
        jvmMain { dependsOn(clientMain) }
        jsMain { dependsOn(clientMain) }

        val clientTest by creating {
            dependsOn(commonTest.get())
        }
        jvmTest { dependsOn(clientTest) }
        jsTest { dependsOn(clientTest) }
    }
}

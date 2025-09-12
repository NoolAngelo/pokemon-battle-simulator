plugins {
    kotlin("jvm") version "1.9.24"
    application
}

repositories {
    mavenCentral()
}

dependencies {
    testImplementation(kotlin("test"))
}

application {
    // Top-level main() in Main.kt compiles to MainKt
    mainClass.set("MainKt")
}

kotlin {
    jvmToolchain(17)
}

// Use current folder as source directory to avoid moving files right now
sourceSets {
    val main by getting {
        java.setSrcDirs(listOf("."))
        resources.setSrcDirs(listOf("resources"))
    }
    val test by getting {
        java.setSrcDirs(listOf("test"))
    }
}

tasks.test {
    useJUnitPlatform()
}

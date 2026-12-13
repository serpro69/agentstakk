package example.profile

import androidx.test.core.app.ActivityScenario
import org.junit.Assert.assertEquals
import org.junit.Test

class ProfileActivityTest {
    @Test
    fun showsGuestTitleOnStart() {
        ActivityScenario.launch(ProfileActivity::class.java).use { scenario ->
            scenario.onActivity { activity ->
                assertEquals("Profile: Guest", activity.title.toString())
            }
        }
    }
}

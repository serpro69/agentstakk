package example.profile

import org.junit.Assert.assertEquals
import org.junit.Test

class ProfileTitleTest {
    @Test
    fun trimsName() {
        assertEquals("Profile: Ada", profileTitle(" Ada "))
    }
}

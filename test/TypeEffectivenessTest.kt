import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

class TypeEffectivenessTest {
    @Test
    fun fireVsGrass_isSuperEffective() {
        val eff = TypeEffectiveness.getEffectiveness("fire", "grass")
        assertEquals(2.0, eff, "Fire should be super effective vs Grass")
        assertEquals("It's super effective!", TypeEffectiveness.getEffectivenessText(eff))
    }

    @Test
    fun fireVsWater_isNotVeryEffective() {
        val eff = TypeEffectiveness.getEffectiveness("fire", "water")
        assertEquals(0.5, eff, "Fire should be not very effective vs Water")
        assertEquals("It's not very effective...", TypeEffectiveness.getEffectivenessText(eff))
    }

    @Test
    fun normalVsGhost_hasNoEffect() {
        val eff = TypeEffectiveness.getEffectiveness("normal", "ghost")
        assertEquals(0.0, eff, "Normal should have no effect vs Ghost")
        assertEquals("It has no effect...", TypeEffectiveness.getEffectivenessText(eff))
    }
}

import kotlin.test.Test
import kotlin.test.assertTrue
import kotlin.random.Random

class DamageCalcTest {
    @Test
    fun emberOnGrass_outdamagesEmberOnWater_onAverage() {
        val bs = BattleSystem(Random(1234))
        val charmander = PokemonDatabase.createPokemon(4, 20)!!
        val bulbasaur = PokemonDatabase.createPokemon(1, 20)!!
        val squirtle = PokemonDatabase.createPokemon(7, 20)!!

        val ember = MoveDatabase.getMove("ember")!!

        // Sample multiple times to smooth randomness (crit and damage roll)
        fun sampleDamage(def: Pokemon): Double {
            var sum = 0.0
            repeat(10) {
                // reset HP to ensure stat calculations aren't affected by faint
                def.currentHp = def.maxHp
                sum += bs.calculateDamage(charmander, def, ember)
            }
            return sum / 10.0
        }

        val dmgVsGrass = sampleDamage(bulbasaur)
        val dmgVsWater = sampleDamage(squirtle)

        assertTrue(dmgVsGrass > dmgVsWater, "Fire move should on average do more vs Grass than vs Water")
    }
}

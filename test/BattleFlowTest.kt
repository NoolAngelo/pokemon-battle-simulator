import kotlin.test.Test
import kotlin.test.assertTrue
import kotlin.random.Random

class BattleFlowTest {
    @Test
    fun swiftAlwaysHits_andDealsDamage() {
        val bs = BattleSystem(Random(42))
        val attacker = PokemonDatabase.createPokemon(25, 15)!! // Pikachu
        val defender = PokemonDatabase.createPokemon(19, 15)!! // Rattata

        val swift = MoveDatabase.getMove("swift")!! // accuracy 999 in our DB

        val before = defender.currentHp
        val result = bs.executeMove(attacker, defender, swift)

        assertTrue(result.success, "Swift should hit")
        assertTrue(defender.currentHp < before, "Defender HP should decrease after hit")
    }
}

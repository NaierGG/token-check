"""The arithmetic a buyer's number rests on, and the wording that carries it."""

import unittest

from tradecheck import cost


class TradeCost(unittest.TestCase):
    def setUp(self):
        # A $1,000,000 pool: $500k of quote and $500k of base at $1 each.
        self.reserve_quote = 500_000.0
        self.reserve_base = 500_000.0
        self.spot = 1.0

    def test_small_buy_costs_about_impact_plus_fee(self):
        trade = cost.trade_cost(100.0, self.reserve_quote, self.reserve_base, self.spot, 0.0025, "raydium")
        self.assertIsNotNone(trade)
        self.assertAlmostEqual(trade.impact_pct, 100 / 500_000, places=12)
        # What the buyer actually pays over the screen price: the fee and the price move compound.
        expected_tokens = 100 * (1 - 0.0025) * 500_000 / (500_000 + 100 * (1 - 0.0025))
        self.assertAlmostEqual(trade.tokens, expected_tokens, places=9)
        self.assertAlmostEqual(trade.total_cost_pct, 100 / expected_tokens - 1, places=12)

    def test_zero_fee_and_zero_size_round_trips_to_nothing(self):
        trade = cost.trade_cost(50.0, self.reserve_quote, self.reserve_base, self.spot, 0.0, "raydium")
        self.assertAlmostEqual(trade.tokens, 50 * 500_000 / 500_050, places=9)
        self.assertAlmostEqual(trade.impact_pct, 50 / 500_000, places=12)

    def test_exit_costs_more_when_the_pool_is_thin(self):
        thick = cost.trade_cost(1_000.0, 5_000_000.0, 5_000_000.0, 1.0, 0.0025, "raydium")
        thin = cost.trade_cost(1_000.0, 20_000.0, 20_000.0, 1.0, 0.0025, "raydium")
        self.assertLess(abs(thick.exit_pct), abs(thin.exit_pct))

    def test_dollars_lost_matches_the_exit_percentage(self):
        trade = cost.trade_cost(250.0, self.reserve_quote, self.reserve_base, self.spot, 0.0025, "pumpswap")
        self.assertAlmostEqual(trade.dollars_lost, 250.0 * abs(trade.exit_pct), places=9)

    def test_bad_inputs_return_none(self):
        self.assertIsNone(cost.trade_cost(0, 1000, 1000, 1.0, 0.0025, "raydium"))
        self.assertIsNone(cost.trade_cost(100, 0, 1000, 1.0, 0.0025, "raydium"))
        self.assertIsNone(cost.trade_cost(100, 1000, 1000, 0.0, 0.0025, "raydium"))

    def test_concentrated_venues_are_flagged_as_estimates(self):
        clmm = cost.trade_cost(100.0, self.reserve_quote, self.reserve_base, 1.0, 0.0025, "orca")
        amm = cost.trade_cost(100.0, self.reserve_quote, self.reserve_base, 1.0, 0.0025, "raydium")
        self.assertTrue(clmm.approximate)
        self.assertFalse(amm.approximate)

    def test_fee_table_falls_back(self):
        self.assertEqual(cost.fee_of("not-a-venue"), cost.DEFAULT_FEE)
        self.assertEqual(cost.fee_of(None), cost.DEFAULT_FEE)
        self.assertEqual(cost.fee_of("orca"), 0.0030)


class Wording(unittest.TestCase):
    def setUp(self):
        self.trade = cost.trade_cost(250.0, 100_000.0, 400_000.0, 0.25, 0.0025, "pumpswap")

    def test_the_sentence_carries_the_numbers(self):
        text = cost.plain_sentence("TEST", self.trade, volume_24h=10_000.0, pool_usd=500_000.0)
        self.assertIn("$250", text)
        self.assertIn("price impact", text)
        self.assertIn("Getting back out", text)

    def test_a_big_trade_against_the_day_is_called_out(self):
        text = cost.plain_sentence("TEST", self.trade, volume_24h=300.0, pool_usd=500_000.0)
        self.assertIn("getting out could take a while", text.lower())

    def test_a_trade_that_moves_the_price_is_not_called_small(self):
        big = cost.trade_cost(2_000.0, 100_000.0, 400_000.0, 0.25, 0.0025, "pumpswap")
        self.assertGreater(big.impact_pct, 0.01)
        text = cost.plain_sentence("TEST", big, volume_24h=10_000_000.0, pool_usd=500_000.0)
        self.assertNotIn("small trade", text)
        self.assertIn("moves the price", text)

    def test_a_dead_pool_says_so(self):
        text = cost.plain_sentence("TEST", self.trade, volume_24h=0.0, pool_usd=500_000.0)
        self.assertIn("has not traded today", text)

    def test_warnings_speak_plainly(self):
        info = {"attributes": {"mint_authority": "DeployerX", "holders": {"count": 120,
                "distribution_percentage": {"top_10": "61%"}}}}
        lines = cost.risk_lines(info, {})
        joined = " ".join(lines)
        self.assertIn("mint more", joined)
        self.assertIn("61%", joined)
        self.assertIn("120", joined)

    def test_no_flags_still_says_something_useful(self):
        lines = cost.risk_lines({"attributes": {"holders": {"count": 5000,
                                 "distribution_percentage": {"top_10": "10%"}}}}, {})
        self.assertEqual(len(lines), 1)
        self.assertIn("risk here is the size of the pool", lines[0])


if __name__ == "__main__":
    unittest.main()

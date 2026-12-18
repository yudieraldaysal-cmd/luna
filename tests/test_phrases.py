import unittest
from datetime import datetime

from luna.domain.phrases import (
    PhrasePools,
    StaticPhraseSource,
    TimeBucket,
    TimeBucketPhraseSource,
)

POOLS = PhrasePools(
    default_prompts=("¿Dime?", "Te escucho."),
    unsure=("No te escuché bien.",),
    exits=("Claro, te espero.",),
    conversational_enable=("Activado.",),
    conversational_disable=("Desactivado.",),
)

MORNING = ("¡Buenos días! ¿Dime?",)
AFTERNOON = ("Buenas tardes, dime.",)
EVENING = ("Buenas noches, ¿dime?",)
NIGHT = ("¿Sí?",)

BUCKETS = (
    TimeBucket(6, 13, MORNING),
    TimeBucket(13, 20, AFTERNOON),
    TimeBucket(20, 24, EVENING),
    TimeBucket(0, 6, NIGHT),
)


def source_at(hour: int) -> TimeBucketPhraseSource:
    return TimeBucketPhraseSource(
        POOLS,
        buckets=BUCKETS,
        clock=lambda: datetime(2026, 8, 23, hour, 0, 0),
    )


class StaticPhraseSourceTest(unittest.TestCase):

    def test_returns_fixed_pools(self) -> None:
        src = StaticPhraseSource(POOLS)
        self.assertEqual(src.prompt_variants(), POOLS.default_prompts)
        self.assertEqual(src.unsure_variants(), POOLS.unsure)
        self.assertEqual(src.exit_phrases(), POOLS.exits)


class TimeBucketPhraseSourceTest(unittest.TestCase):

    def test_morning_bucket(self) -> None:
        self.assertEqual(source_at(8).prompt_variants(), MORNING)

    def test_afternoon_bucket(self) -> None:
        self.assertEqual(source_at(14).prompt_variants(), AFTERNOON)

    def test_evening_bucket(self) -> None:
        self.assertEqual(source_at(22).prompt_variants(), EVENING)

    def test_night_bucket_wraps_past_midnight(self) -> None:
        self.assertEqual(source_at(2).prompt_variants(), NIGHT)

    def test_unsure_and_exit_are_not_time_dependent(self) -> None:
        self.assertEqual(source_at(8).unsure_variants(), POOLS.unsure)
        self.assertEqual(source_at(23).exit_phrases(), POOLS.exits)

    def test_empty_bucket_falls_back_to_default(self) -> None:
        empty = (TimeBucket(6, 13, ()),)
        src = TimeBucketPhraseSource(
            POOLS,
            buckets=empty,
            clock=lambda: datetime(2026, 8, 23, 9, 0, 0),
        )
        self.assertEqual(src.prompt_variants(), POOLS.default_prompts)

    def test_gap_between_buckets_falls_back_to_default(self) -> None:
        gapped = (TimeBucket(6, 12, MORNING),)
        for hour in (5, 13, 21):
            with self.subTest(hour=hour):
                src = TimeBucketPhraseSource(
                    POOLS,
                    buckets=gapped,
                    clock=lambda h=hour: datetime(2026, 8, 23, h, 0, 0),
                )
                self.assertEqual(src.prompt_variants(), POOLS.default_prompts)


if __name__ == "__main__":
    unittest.main()

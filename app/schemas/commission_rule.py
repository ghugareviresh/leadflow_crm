
from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


class CommissionRuleSlab(BaseModel):
    min_amount: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    max_amount: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=12,
        decimal_places=2
    )

    percentage: Decimal = Field(
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2
    )


class CommissionRuleSetCreate(BaseModel):
    rules: list[CommissionRuleSlab] = Field(
        min_length=1
    )

    @model_validator(mode="after")
    def validate_rule_slabs(self):
        rules = self.rules

        # First slab must start at zero.
        if rules[0].min_amount != Decimal("0.00"):
            raise ValueError(
                "The first commission slab must start at 0.00."
            )

        for index, rule in enumerate(rules):

            # Every slab except the last must have a maximum.
            if index < len(rules) - 1:
                if rule.max_amount is None:
                    raise ValueError(
                        "Only the last commission slab can have "
                        "an unlimited maximum."
                    )

                next_rule = rules[index + 1]

                expected_min = (
                    rule.max_amount + Decimal("0.01")
                )

                if next_rule.min_amount != expected_min:
                    raise ValueError(
                        "Commission slabs must be continuous "
                        "without gaps or overlaps."
                    )

            # Last slab must have no maximum.
            else:
                if rule.max_amount is not None:
                    raise ValueError(
                        "The last commission slab must have "
                        "an unlimited maximum."
                    )

        return self


class CommissionRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    min_amount: Decimal
    max_amount: Decimal | None
    percentage: Decimal
    version: int
    is_active: bool
    created_by: int
    created_at: datetime

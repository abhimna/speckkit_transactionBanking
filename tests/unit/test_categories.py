from transaction_summary.domain.categories import Category, CategoryKind


class TestCategoryVocabulary:
    def test_expense_categories_have_expense_kind(self):
        for name in ["groceries", "dining", "transport", "housing", "utilities",
                     "entertainment", "shopping", "health", "education", "travel",
                     "other_expense"]:
            assert Category(name).kind == CategoryKind.EXPENSE

    def test_income_categories_have_income_kind(self):
        for name in ["salary", "refund", "transfer_in", "other_income"]:
            assert Category(name).kind == CategoryKind.INCOME

    def test_membership_is_exhaustive(self):
        import pytest
        with pytest.raises(ValueError):
            Category("petrol")

    def test_non_discretionary_categories(self):
        # Necessities a customer has little realistic room to cut (research R12) — deliberately
        # includes groceries and education, not just the obvious utility bills.
        assert Category.HOUSING.discretionary is False
        assert Category.UTILITIES.discretionary is False
        assert Category.HEALTH.discretionary is False
        assert Category.GROCERIES.discretionary is False
        assert Category.EDUCATION.discretionary is False

    def test_discretionary_categories(self):
        assert Category.DINING.discretionary is True
        assert Category.ENTERTAINMENT.discretionary is True
        assert Category.SHOPPING.discretionary is True
        assert Category.TRAVEL.discretionary is True

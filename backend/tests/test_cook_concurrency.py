from decimal import Decimal
import threading

from app.db.session import SessionLocal
from app.models.meal_plan import MealPlanStatus
from app.services.cook_meal import cook_meal
from app.services.inventory_errors import InsufficientInventoryError
from app.services.meal_plan_errors import MealPlanValidationError
from tests.cook_helpers import make_cook_graph


def test_concurrent_cooks_same_instance_one_succeeds() -> None:
    db, household, user, _onion, instance = make_cook_graph(
        onion_qty="1",
        onion_stock="1",
        onion_cost="2",
    )
    db.close()
    barrier = threading.Barrier(2)
    results: list[object] = []

    def worker() -> None:
        session = SessionLocal()
        try:
            barrier.wait(timeout=10)
            cook_meal(session, household.id, instance.id, user.id)
            results.append("ok")
        except Exception as exc:
            results.append(exc)
        finally:
            session.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    oks = [row for row in results if row == "ok"]
    errs = [row for row in results if row != "ok"]
    assert len(oks) == 1
    assert len(errs) == 1
    assert isinstance(errs[0], (MealPlanValidationError, InsufficientInventoryError))

    check = SessionLocal()
    try:
        from app.models.meal_plan import MealPlanInstance

        cooked = check.get(MealPlanInstance, instance.id)
        assert cooked is not None
        assert cooked.status == MealPlanStatus.COOKED
    finally:
        check.close()


def test_concurrent_cooks_overlapping_lots_never_negative() -> None:
    db, household, user, onion, first = make_cook_graph(
        onion_qty="1",
        onion_stock="1",
        onion_cost="2",
    )
    from datetime import date
    from app.schemas.meal_plan import MealPlanInstanceCreate
    from app.schemas.recipe import RecipeCreate, RecipeIngredientCreate
    from app.services.meal_plan import create_instance_from_template
    from app.services.recipes import create_recipe
    from app.models.meal_plan import MealType
    from sqlalchemy import select
    from app.models import InventoryLot

    recipe = create_recipe(
        db,
        household.id,
        RecipeCreate(
            name="Other",
            ingredients=[
                RecipeIngredientCreate(
                    food_item_id=onion.id,
                    quantity=Decimal("1"),
                    unit="lb",
                    sort_order=0,
                )
            ],
        ),
    )
    second = create_instance_from_template(
        db,
        household.id,
        user.id,
        MealPlanInstanceCreate(
            recipe_id=recipe.id,
            planned_date=date.today(),
            meal_type=MealType.LUNCH,
        ),
    )
    db.close()

    barrier = threading.Barrier(2)
    results: list[object] = []

    def worker(instance_id) -> None:
        session = SessionLocal()
        try:
            barrier.wait(timeout=10)
            cook_meal(session, household.id, instance_id, user.id)
            results.append("ok")
        except Exception as exc:
            results.append(exc)
        finally:
            session.close()

    threads = [
        threading.Thread(target=worker, args=(first.id,)),
        threading.Thread(target=worker, args=(second.id,)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    assert results.count("ok") == 1
    assert any(isinstance(row, InsufficientInventoryError) for row in results if row != "ok")

    check = SessionLocal()
    try:
        lots = list(check.scalars(select(InventoryLot).where(InventoryLot.food_item_id == onion.id)))
        for lot in lots:
            assert lot.remaining_quantity >= 0
    finally:
        check.close()

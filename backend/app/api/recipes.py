import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.recipe import (
    RecipeCreate,
    RecipeIngredientRead,
    RecipeListItem,
    RecipeListResponse,
    RecipePreviewRead,
    RecipeRead,
    RecipeUpdate,
)
from app.services.recipe_errors import (
    RecipeForbiddenError,
    RecipeNotFoundError,
    RecipeValidationError,
)
from app.services.recipe_preview import estimate_recipe_totals, preview_recipe
from app.services.recipes import (
    create_recipe,
    deactivate_recipe,
    get_recipe_or_raise,
    list_recipes,
    update_recipe,
)

router = APIRouter(prefix="/recipes", tags=["recipes"])


def _http_for_recipe_error(exc: Exception) -> HTTPException:
    if isinstance(exc, RecipeNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, RecipeForbiddenError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    if isinstance(exc, RecipeValidationError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.to_error_detail(),
        )
    raise exc


def _ingredient_read(ingredient) -> RecipeIngredientRead:
    item = ingredient.food_item
    return RecipeIngredientRead(
        id=ingredient.id,
        recipe_id=ingredient.recipe_id,
        food_item_id=ingredient.food_item_id,
        food_item_name=item.name if item is not None else "",
        canonical_unit=item.canonical_unit if item is not None else "",
        quantity=ingredient.quantity,
        unit=ingredient.unit,
        notes=ingredient.notes,
        sort_order=ingredient.sort_order,
    )


def _recipe_read(recipe) -> RecipeRead:
    ingredients = sorted(recipe.ingredients, key=lambda row: row.sort_order)
    return RecipeRead(
        id=recipe.id,
        household_id=recipe.household_id,
        name=recipe.name,
        description=recipe.description,
        instructions=recipe.instructions,
        active=recipe.active,
        created_at=recipe.created_at,
        updated_at=recipe.updated_at,
        ingredients=[_ingredient_read(row) for row in ingredients],
    )


def _list_item(recipe, estimated_total_cost=None) -> RecipeListItem:
    return RecipeListItem(
        id=recipe.id,
        household_id=recipe.household_id,
        name=recipe.name,
        description=recipe.description,
        active=recipe.active,
        ingredient_count=len(recipe.ingredients),
        estimated_total_cost=estimated_total_cost,
        created_at=recipe.created_at,
        updated_at=recipe.updated_at,
    )


@router.get("", response_model=RecipeListResponse)
def get_recipes(
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecipeListResponse:
    recipes = list_recipes(
        db,
        current_user.household_id,
        include_inactive=include_inactive,
    )
    totals = estimate_recipe_totals(db, current_user.household_id, recipes)
    return RecipeListResponse(
        items=[
            _list_item(recipe, totals.get(recipe.id)) for recipe in recipes
        ]
    )


@router.post(
    "",
    response_model=RecipeRead,
    status_code=status.HTTP_201_CREATED,
)
def post_recipe(
    payload: RecipeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecipeRead:
    try:
        recipe = create_recipe(db, current_user.household_id, payload)
    except (RecipeValidationError, RecipeNotFoundError, RecipeForbiddenError) as exc:
        raise _http_for_recipe_error(exc) from exc
    return _recipe_read(recipe)


@router.get("/{recipe_id}", response_model=RecipeRead)
def get_recipe_detail(
    recipe_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecipeRead:
    try:
        recipe = get_recipe_or_raise(db, current_user.household_id, recipe_id)
    except RecipeNotFoundError as exc:
        raise _http_for_recipe_error(exc) from exc
    return _recipe_read(recipe)


@router.get("/{recipe_id}/preview", response_model=RecipePreviewRead)
def get_recipe_preview(
    recipe_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecipePreviewRead:
    try:
        return preview_recipe(db, current_user.household_id, recipe_id)
    except (RecipeNotFoundError, RecipeForbiddenError) as exc:
        raise _http_for_recipe_error(exc) from exc


@router.patch("/{recipe_id}", response_model=RecipeRead)
def patch_recipe(
    recipe_id: uuid.UUID,
    payload: RecipeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecipeRead:
    try:
        recipe = update_recipe(db, current_user.household_id, recipe_id, payload)
    except (RecipeValidationError, RecipeNotFoundError, RecipeForbiddenError) as exc:
        raise _http_for_recipe_error(exc) from exc
    return _recipe_read(recipe)


@router.delete("/{recipe_id}", response_model=RecipeRead)
def delete_recipe(
    recipe_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecipeRead:
    try:
        recipe = deactivate_recipe(db, current_user.household_id, recipe_id)
    except RecipeNotFoundError as exc:
        raise _http_for_recipe_error(exc) from exc
    return _recipe_read(recipe)

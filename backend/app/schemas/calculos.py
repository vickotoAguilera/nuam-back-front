
from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


# Corresponde a NUMERIC(10, 8) del DDL.
# Se permiten hasta 2 dígitos enteros y 8 decimales.
FactorValue = Annotated[
    Decimal,
    Field(
        max_digits=10,
        decimal_places=8,
        allow_inf_nan=False,
    ),
]

OptionalFactorValue = Annotated[
    Decimal | None,
    Field(
        max_digits=10,
        decimal_places=8,
        allow_inf_nan=False,
    ),
]

AmountValue = Annotated[
    Decimal,
    Field(allow_inf_nan=False),
]


class SchemaBase(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


# -------------------------------------------------------------------
# Factores tributarios F8 a F37
# -------------------------------------------------------------------

class FactoresBase(SchemaBase):
    factor_08: FactorValue = Decimal("0")
    factor_09: FactorValue = Decimal("0")
    factor_10: FactorValue = Decimal("0")
    factor_11: FactorValue = Decimal("0")
    factor_12: FactorValue = Decimal("0")
    factor_13: FactorValue = Decimal("0")
    factor_14: FactorValue = Decimal("0")
    factor_15: FactorValue = Decimal("0")
    factor_16: FactorValue = Decimal("0")
    factor_17: FactorValue = Decimal("0")
    factor_18: FactorValue = Decimal("0")
    factor_19: FactorValue = Decimal("0")

    factor_20: FactorValue = Decimal("0")
    factor_21: FactorValue = Decimal("0")
    factor_22: FactorValue = Decimal("0")
    factor_23: FactorValue = Decimal("0")
    factor_24: FactorValue = Decimal("0")
    factor_25: FactorValue = Decimal("0")
    factor_26: FactorValue = Decimal("0")
    factor_27: FactorValue = Decimal("0")
    factor_28: FactorValue = Decimal("0")
    factor_29: FactorValue = Decimal("0")
    factor_30: FactorValue = Decimal("0")
    factor_31: FactorValue = Decimal("0")
    factor_32: FactorValue = Decimal("0")
    factor_33: FactorValue = Decimal("0")

    factor_34: FactorValue = Decimal("0")
    factor_35: FactorValue = Decimal("0")
    factor_36: FactorValue = Decimal("0")
    factor_37: FactorValue = Decimal("0")

    @model_validator(mode="after")
    def validar_suma_factores_base(self):
        suma = sum(
            getattr(self, f"factor_{numero:02d}")
            for numero in range(8, 20)
        )

        if suma > Decimal("1.00000000"):
            raise ValueError(
                "La suma de los factores F8 a F19 "
                "no puede superar 1.00000000."
            )

        return self


# Entrada para registrar los factores de una calificación.
# La calificacion_id se recibe mediante el parámetro de ruta,
# no desde el cuerpo de la petición.
class FactoresCreate(FactoresBase):
    pass


# Entrada para modificar uno o varios factores existentes.
class FactoresUpdate(SchemaBase):
    factor_08: OptionalFactorValue = None
    factor_09: OptionalFactorValue = None
    factor_10: OptionalFactorValue = None
    factor_11: OptionalFactorValue = None
    factor_12: OptionalFactorValue = None
    factor_13: OptionalFactorValue = None
    factor_14: OptionalFactorValue = None
    factor_15: OptionalFactorValue = None
    factor_16: OptionalFactorValue = None
    factor_17: OptionalFactorValue = None
    factor_18: OptionalFactorValue = None
    factor_19: OptionalFactorValue = None

    factor_20: OptionalFactorValue = None
    factor_21: OptionalFactorValue = None
    factor_22: OptionalFactorValue = None
    factor_23: OptionalFactorValue = None
    factor_24: OptionalFactorValue = None
    factor_25: OptionalFactorValue = None
    factor_26: OptionalFactorValue = None
    factor_27: OptionalFactorValue = None
    factor_28: OptionalFactorValue = None
    factor_29: OptionalFactorValue = None
    factor_30: OptionalFactorValue = None
    factor_31: OptionalFactorValue = None
    factor_32: OptionalFactorValue = None
    factor_33: OptionalFactorValue = None

    factor_34: OptionalFactorValue = None
    factor_35: OptionalFactorValue = None
    factor_36: OptionalFactorValue = None
    factor_37: OptionalFactorValue = None

    @model_validator(mode="after")
    def validar_campos_modificacion(self):
        campos_enviados = self.model_fields_set

        if not campos_enviados:
            raise ValueError(
                "Debe proporcionar al menos un factor para modificar."
            )

        for campo in campos_enviados:
            if getattr(self, campo) is None:
                raise ValueError(
                    f"El campo {campo} no puede ser nulo."
                )

        return self


# Respuesta de factores almacenados.
class FactoresResponse(FactoresBase):
    id: UUID
    calificacion_id: UUID
    creado_el: datetime

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


# -------------------------------------------------------------------
# Cálculo de factores a partir de montos
# -------------------------------------------------------------------

# Factores especiales que se ingresan directamente.
# No se les aplica la fórmula general de F8 a F33.
class FactoresEspecialesInput(SchemaBase):
    factor_34: FactorValue = Decimal("0")
    factor_35: FactorValue = Decimal("0")
    factor_36: FactorValue = Decimal("0")
    factor_37: FactorValue = Decimal("0")


class CalculoMontosRequest(SchemaBase):
    # Montos correspondientes a F8-F19.
    monto_08: AmountValue
    monto_09: AmountValue
    monto_10: AmountValue
    monto_11: AmountValue
    monto_12: AmountValue
    monto_13: AmountValue
    monto_14: AmountValue
    monto_15: AmountValue
    monto_16: AmountValue
    monto_17: AmountValue
    monto_18: AmountValue
    monto_19: AmountValue

    # Montos correspondientes a F20-F33.
    monto_20: AmountValue
    monto_21: AmountValue
    monto_22: AmountValue
    monto_23: AmountValue
    monto_24: AmountValue
    monto_25: AmountValue
    monto_26: AmountValue
    monto_27: AmountValue
    monto_28: AmountValue
    monto_29: AmountValue
    monto_30: AmountValue
    monto_31: AmountValue
    monto_32: AmountValue
    monto_33: AmountValue

    # F34-F37 se reciben como factores directos.
    factores_especiales: FactoresEspecialesInput = Field(
        default_factory=FactoresEspecialesInput
    )

    @model_validator(mode="after")
    def validar_base_calculo(self):
        base = sum(
            getattr(self, f"monto_{numero:02d}")
            for numero in range(8, 20)
        )

        if base == Decimal("0"):
            raise ValueError(
                "La base de cálculo (suma de montos F8-F19) "
                "no puede ser cero."
            )

        return self


# Resultado del cálculo.
# La base se informa, pero no se almacena en factores_mensuales.
class CalculoFactoresResponse(FactoresBase):
    base_calculo: Decimal

    @model_validator(mode="after")
    def validar_base_calculo(self):
        if not self.base_calculo.is_finite():
            raise ValueError(
                "La base de cálculo debe ser un número finito."
            )

        if self.base_calculo == Decimal("0"):
            raise ValueError(
                "La base de cálculo no puede ser cero."
            )

        return self

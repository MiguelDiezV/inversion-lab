## 9. Análisis de sensibilidad

Se repite el experimento completo (cuadrícula, walk-forward, ventanas y control al azar con 50 simulaciones) cambiando un supuesto cada vez. Generado por `scripts/sensibilidad.py`.

- De 28 combinaciones (escenario × con/sin Bitcoin), B gana a A en **11**, supera el umbral de +0,25 pp en **3** y cumple todos los criterios en **0**.
- Mejor caso para el satélite: inicio del periodo de prueba = 2018 (sin Bitcoin), +0,56 pp, ganando en el 17 % de las ventanas de 3 años.
- Peor caso: comisiones ETF/ETP = 0,25 % con mínimo 3 € (broker caro) (con Bitcoin), −1,33 pp.
- **Dónde se debilita la conclusión**: B supera el umbral de +0,25 pp en:
  - inicio del periodo de prueba = 2016, sin Bitcoin: +0,28 pp; pero solo gana en el 12 % de las ventanas de 3 años, su máxima caída es +2,3 pp peor.
  - inicio del periodo de prueba = 2018, con Bitcoin: +0,46 pp; pero solo gana en el 33 % de las ventanas de 3 años.
  - inicio del periodo de prueba = 2018, sin Bitcoin: +0,56 pp; pero solo gana en el 17 % de las ventanas de 3 años, su máxima caída es +2,3 pp peor.
  Es decir, la ventaja aparece con periodos de prueba más cortos y recientes, en los que pesa más la caída de 2020 (la ventana 2020-2022 es la única de 3 años en que B gana con claridad, ver sección 3); no se repite en el resto de ventanas.

![Sensibilidad](figuras/sensibilidad.png)

| supuesto | escenario | Bitcoin | XIRR A | XIRR B | B − A | B − A (regla fija) | ventanas 3 a ganadas | supera al azar | ¿validado? |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|
| % satélite | 5 % | con | 18,06 % | 17,72 % | −0,34 pp | −0,35 pp | 20 % | 70 % | no |
| % satélite | 5 % | sin | 11,41 % | 11,39 % | −0,02 pp | −0,02 pp | 10 % | 68 % | no |
| % satélite | 10 % | con | 18,06 % | 17,40 % | −0,66 pp | −0,68 pp | 20 % | 70 % | no |
| % satélite | 10 % | sin | 11,41 % | 11,41 % | +0,00 pp | +0,00 pp | 10 % | 70 % | no |
| % satélite | 15 % (base) | con | 18,06 % | 17,07 % | −0,99 pp | −1,02 pp | 20 % | 70 % | no |
| % satélite | 15 % (base) | sin | 11,41 % | 11,43 % | +0,02 pp | +0,02 pp | 20 % | 70 % | no |
| % satélite | 20 % | con | 18,06 % | 16,73 % | −1,33 pp | −1,37 pp | 20 % | 70 % | no |
| % satélite | 20 % | sin | 11,41 % | 11,45 % | +0,04 pp | +0,04 pp | 20 % | 70 % | no |
| inicio del periodo de prueba | 2010 | con | 14,59 % | 13,99 % | −0,60 pp | +0,03 pp | 14 % | 52 % | no |
| inicio del periodo de prueba | 2010 | sin | 11,52 % | 11,40 % | −0,13 pp | +0,07 pp | 14 % | 52 % | no |
| inicio del periodo de prueba | 2012 | con | 15,95 % | 15,10 % | −0,85 pp | −0,44 pp | 17 % | 42 % | no |
| inicio del periodo de prueba | 2012 | sin | 11,50 % | 11,28 % | −0,22 pp | +0,39 pp | 17 % | 44 % | no |
| inicio del periodo de prueba | 2014 (base) | con | 18,06 % | 17,07 % | −0,99 pp | −1,02 pp | 20 % | 70 % | no |
| inicio del periodo de prueba | 2014 (base) | sin | 11,41 % | 11,43 % | +0,02 pp | +0,02 pp | 20 % | 70 % | no |
| inicio del periodo de prueba | 2016 | con | 16,13 % | 15,65 % | −0,48 pp | −0,53 pp | 25 % | 90 % | no |
| inicio del periodo de prueba | 2016 | sin | 11,76 % | 12,05 % | +0,28 pp | +0,28 pp | 12 % | 90 % | no |
| inicio del periodo de prueba | 2018 | con | 12,96 % | 13,43 % | +0,46 pp | +0,36 pp | 33 % | 100 % | no |
| inicio del periodo de prueba | 2018 | sin | 12,16 % | 12,72 % | +0,56 pp | +0,56 pp | 17 % | 96 % | no |
| comisiones ETF/ETP | sin comisiones | con | 19,39 % | 18,52 % | −0,87 pp | −0,90 pp | 20 % | 74 % | no |
| comisiones ETF/ETP | sin comisiones | sin | 11,41 % | 11,47 % | +0,05 pp | +0,05 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,12 % sin mínimo (plan Premium) | con | 19,38 % | 18,51 % | −0,87 pp | −0,90 pp | 20 % | 74 % | no |
| comisiones ETF/ETP | 0,12 % sin mínimo (plan Premium) | sin | 11,41 % | 11,46 % | +0,05 pp | +0,05 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,12 % con mínimo 1 € (MyInvestor) (base) | con | 18,06 % | 17,07 % | −0,99 pp | −1,02 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,12 % con mínimo 1 € (MyInvestor) (base) | sin | 11,41 % | 11,43 % | +0,02 pp | +0,02 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,25 % con mínimo 3 € (broker caro) | con | 14,92 % | 13,58 % | −1,33 pp | −1,37 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,25 % con mínimo 3 € (broker caro) | sin | 11,41 % | 11,36 % | −0,05 pp | −0,05 pp | 10 % | 68 % | no |
| liquidez remunerada | 2 % anual | con | 18,06 % | 17,07 % | −0,99 pp | −1,01 pp | 20 % | 74 % | no |
| liquidez remunerada | 2 % anual | sin | 11,41 % | 11,45 % | +0,04 pp | +0,04 pp | 20 % | 70 % | no |

# VO3LK3R – RBAC Policy (Role-Based Access Control)

## 1. Zielsetzung
Sicherstellung des Least-Privilege-Prinzips für alle Agenten, menschlichen Operatoren und System-Prozesse.

## 2. Rollendefinitionen
| Rolle | Beschreibung | Berechtigungen |
| :--- | :--- | :--- |
| **Admin** | Vollzugriff auf Infrastruktur & Secrets | Read/Write/Delete auf allen Ebenen |
| **Auditor** | Prüfung von Logs und Evidence | Read-only auf Audit-Logs & Manifest |
| **Agent_Worker** | Ausführung von Standard-Tasks | Read SharedState, Write Traces |
| **Financial_Ops** | Verwaltung von Revenue & Payments | Read/Write auf Revenue-Logs & Catalog |

## 3. Zugriffsmatrix
Detaillierte Matrix unter `ops/rbac_matrix.csv`.

## 4. Revisionszyklus
Vierteljährliche Überprüfung der Berechtigungen.

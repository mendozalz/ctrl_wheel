# CtrlWheel

[Español](README.md) · [English](README.en.md)

Un selector flotante rápido de copias recientes para `Ctrl+V`

> **Créditos y aviso de fork:** Este repositorio es un fork de [Duneholy/ctrl_wheel](https://github.com/Duneholy/ctrl_wheel), creado originalmente por **Yury Mikhno**. Todo el crédito original le pertenece a él; este fork transforma la experiencia en **Linux (X11)** en una paleta moderna *dark-glass* enfocada exclusivamente en **Recent Copies**, con borrado individual/por lotes, reordenamiento, atajos rápidos, empaquetado nativo `.deb` y mejoras de seguridad.

Mantén `Ctrl+V` un instante más (~300 ms) y aparecerá una paleta flotante translúcida junto al cursor para elegir, reordenar o limpiar cualquiera de tus últimas 10 copias guardadas. Un toque rápido de `Ctrl+V` sigue pegando normalmente. Todo se ejecuta localmente en tu equipo y nunca se envía nada a la red.

<p align="center">
  <img src="docs/screenshots/linux-recent.png" alt="CtrlWheel en Linux mostrando la nueva paleta dark-glass de Recent Copies" width="440" />
</p>

Autor original: **Yury Mikhno** ([Duneholy/ctrl_wheel](https://github.com/Duneholy/ctrl_wheel))  
Mantenedor del fork: **mendozalz** ([mendozalz/ctrl_wheel](https://github.com/mendozalz/ctrl_wheel))

[![Linux](https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)](https://kernel.org/)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![GTK3](https://img.shields.io/badge/GTK3%20%2B%20Cairo-4A86CF?style=for-the-badge&logo=gnome&logoColor=white)](https://www.gtk.org/)
[![C#](https://img.shields.io/badge/C%23-239120?style=for-the-badge&logo=csharp&logoColor=white)](https://learn.microsoft.com/dotnet/csharp/)
[![Windows](https://img.shields.io/badge/Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![macOS](https://img.shields.io/badge/macOS-000000?style=for-the-badge&logo=apple&logoColor=white)](https://www.apple.com/macos/)

---

## Por qué se realizaron estos cambios

En el uso diario del proyecto original se identificaron tres puntos clave que motivaron la evolución de este fork:

1. **Enfoque exclusivo en `Recent Copies` (se eliminaron *As a table*, *Plain text* y *As a list* en Linux):**
   - Las secciones de formateo (*As a table*, *Plain text* y *As a list*) resultaban poco funcionales en el flujo real de trabajo y añadían fricción al obligar a pasar primero por una rueda radial para llegar al historial.
   - Al dejar únicamente **Recent Copies**, mantener `Ctrl+V` abre directamente la lista de copias recientes lista para pegar con un solo clic o pulsando una tecla numérica (`1`–`9` / `0`).
2. **Gestión real del historial (eliminar individualmente, eliminar por lotes y reordenar):**
   - Originalmente el historial era de solo lectura: no se podía borrar una copia innecesaria o sensible ni priorizar arriba las copias más repetitivas.
   - Ahora puedes eliminar copias al vuelo (`×` / `Del`), moverlas de posición (`↑` / `↓` o `Alt+↑`/`Alt+↓`) y abrir el gestor completo (**Manage Recent Copies…**) con casillas de selección múltiple, *Select all*, *Delete selected*, *Clear all* y reordenamiento por arrastrar y soltar (`⋮⋮`).
3. **Interfaz más moderna y llamativa (*dark-glass*):**
   - Se rediseñó la UI nativa en **GTK3 + Cairo + PangoCairo** con estética de vidrio oscuro translúcido, resplandor ambiental tintado según tu color de acento, borde luminoso, soporte completo de Unicode/emojis y diálogos de gestión y transparencia estilizados con CSS a juego.

---

## En qué sistema operativo funciona así y por qué

| Plataforma | Estado en este fork | Motivo |
| --- | --- | --- |
| **Linux (X11 / XWayland)** | **Versión principal actualizada** (solo `Recent Copies`, gestor de borrado individual/lotes, reordenamiento, paleta *dark-glass* y paquete `.deb`). | Es el entorno activo de desarrollo, uso y pruebas de este fork (`Python` + `GTK3` + `Cairo` + `PangoCairo` + `AyatanaAppIndicator3` + `python3-xlib` + `xclip`). Requiere **X11** (o XWayland) porque **Wayland puro** impide por seguridad que una aplicación capture globalmente `Ctrl+V` e inyecte pegados en otras ventanas. |
| **Windows 10 y 11** (`src/CtrlWheel/`) | **Conserva la versión original** del repositorio upstream (rueda con las 4 secciones, sin gestor de borrado/reordenamiento ni rediseño *dark-glass*). | Está escrita en **C# / .NET / WPF**, por lo que compilar, depurar y validar la UI y los hooks nativos requiere un entorno Windows con el SDK de .NET para escritorio. |
| **macOS** (`desktop/`) | **Conserva la versión original** del repositorio upstream (rueda con las 4 secciones). | Está construida con **Electron + librería nativa Objective-C (`WheelGlass.dylib`)**, lo que requiere macOS y Xcode para compilar, firmar y probar los permisos de Accesibilidad / Input Monitoring. |

---

## Qué incluye en Linux (X11)

| Función | Descripción |
| --- | --- |
| **Recent Copies** (Paleta *dark-glass*) | Guarda en memoria las últimas 10 copias mientras CtrlWheel está activo y las abre directamente al mantener `Ctrl+V`. |
| **Pegado ultrarrápido** | Haz clic en cualquier fila, usa `↑`/`↓` + `Enter`, o pulsa **`1`–`9`** (y **`0`** para la copia #10) para pegar al instante. |
| **Acciones rápidas en la paleta** | En la fila activa aparecen controles en línea para subir (`↑`), bajar (`↓`) o eliminar (`×`) sin cerrar el panel; también funcionan `Alt+↑`/`Alt+↓` (o `Shift+↑`/`Shift+↓`) y `Delete`/`BackSpace`. |
| **Manage Recent Copies…** | Ventana dedicada (desde el botón **Manage** de la paleta o desde el icono de la bandeja) con selección múltiple, *Select all*, **Delete selected**, **Clear all**, borrado individual y reordenamiento con arrastrar y soltar (`⋮⋮`) o botones `↑`/`↓`. |
| **Accent color…** | Permite elegir cualquier color de acento; el resplandor, las insignias y el contraste del texto se adaptan automáticamente. |
| **Glass Transparency…** | Control deslizante (10%–100%) para ajustar la opacidad del efecto vidrio oscuro (*smoked glass* a *obsidian*). |
| **Start with system** | Casilla en el menú del icono en la bandeja para iniciar CtrlWheel automáticamente al encender el equipo (gestiona `~/.config/autostart/ctrlwheel.desktop` según el estándar XDG Autostart). |

Un toque rápido de `Ctrl+V`, los campos de contraseña y los atajos que combinan `Shift`, `Alt` o `Win` no activan la paleta.

---

## Instalación y uso

### Linux (X11) — Versión recomendada con todas las mejoras

Requiere una sesión **X11** (o XWayland) y dependencias estándar de GTK3 en Debian / Ubuntu.

#### Opción 1: Compilar e instalar el paquete `.deb` (Debian / Ubuntu)

```bash
git clone https://github.com/mendozalz/ctrl_wheel.git
cd ctrl_wheel
bash linux/build-deb.sh
sudo apt install --reinstall ./dist/ctrlwheel_1.3.0_all.deb
ctrlwheel &
```

#### Opción 2: Ejecutar directamente desde el código fuente

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 xclip python3-venv
bash linux/run.sh
```

El icono aparecerá en la bandeja del sistema.

---

### Windows 10 y 11 (implementación original)

> **Nota:** Esta versión conserva la rueda original de 4 secciones (*As a table*, *Plain text*, *As a list* y *Recent copies*).

El mismo ejecutable `CtrlWheel.exe` funciona en Windows 10 y Windows 11. Al abrirlo se ejecuta en la bandeja del sistema sin ventanas visibles (y ofrece la opción *Start with Windows* en el menú del icono).

Requisitos en Windows:
- [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0) (con soporte de escritorio para Windows).

```powershell
git clone https://github.com/mendozalz/ctrl_wheel.git
cd ctrl_wheel
dotnet publish src/CtrlWheel/CtrlWheel.csproj -c Release -o publish
```

Esto genera un único ejecutable autocontenido en **`publish\CtrlWheel.exe`** (`win-x64`). También puedes descargar compilaciones previas oficiales desde los [releases del repositorio original](https://github.com/Duneholy/ctrl_wheel/releases).

---

### macOS (implementación original)

> **Nota:** Esta versión conserva la rueda original de 4 secciones (*As a table*, *Plain text*, *As a list* y *Recent copies*).

En macOS el atajo es `Command+V`. Mantén `Command+V` un instante más para abrir la rueda; haz clic en una sección o en el botón central **Paste** para pegar, o pulsa `Esc` para cancelar.

1. Descarga **`CtrlWheel-1.3.0.dmg`** desde [Releases del repositorio original](https://github.com/Duneholy/ctrl_wheel/releases/latest) (compatible con Apple Silicon e Intel).
2. Abre el archivo `.dmg` y ejecuta **`Install CtrlWheel.command`**.
3. Activa **CtrlWheel** en **Privacidad y seguridad → Accesibilidad** y **Supervisión de entrada (Input Monitoring)**.

<p align="center">
  <img src="docs/screenshots/ctrlwheel_gif.gif" alt="Ejemplo de uso original de CtrlWheel" width="480" />
</p>

---

## Estructura del proyecto

```text
linux/               # Linux X11 (Python / GTK3 / AyatanaAppIndicator3 / build-deb.sh) — versión principal del fork
shared/              # Lógica del historial (borrar individual/lotes, reordenar) y UI dark-glass GTK3+Cairo+PangoCairo
src/CtrlWheel/       # Windows 10 y 11 (C# / .NET / WPF — upstream original)
desktop/             # macOS (Electron — upstream original)
```

La configuración se guarda localmente en:
- **Linux:** `~/.config/CtrlWheel`
- **Windows:** `%APPDATA%\CtrlWheel`
- **macOS:** `~/Library/Application Support/CtrlWheel`

Las copias recientes viven únicamente en memoria mientras el programa está en ejecución.

---

## Créditos y Licencia

Proyecto creado originalmente por **Yury Mikhno** en [Duneholy/ctrl_wheel](https://github.com/Duneholy/ctrl_wheel).

[MIT](LICENSE) © Yury Mikhno, 2026

# CtrlWheel

[Español](README.md) · [English](README.en.md)

Una rueda de pegado rápido para `Ctrl+V`

> **Créditos y aviso de fork:** Este repositorio es un fork de [Duneholy/ctrl_wheel](https://github.com/Duneholy/ctrl_wheel), creado originalmente por **Yury Mikhno**. Todo el crédito original le pertenece a él; este fork añade una experiencia nativa en **GTK3 + Cairo** para Linux (X11), interacción con rueda fija al hacer clic, empaquetado nativo `.deb` y mejoras de seguridad.

Mantén `Ctrl+V` un instante más y aparecerán círculos translúcidos alrededor del cursor para pegar como tabla, texto sin formato, lista o elegir una de las últimas copias.

<p align="center">
  <img src="docs/screenshots/ctrlwheel_gif.gif" alt="Ejemplo de uso de CtrlWheel" width="520" />
</p>

Autor original: **Yury Mikhno** ([Duneholy/ctrl_wheel](https://github.com/Duneholy/ctrl_wheel))  
Mantenedor del fork: **mendozalz** ([mendozalz/ctrl_wheel](https://github.com/mendozalz/ctrl_wheel))

[![C#](https://img.shields.io/badge/C%23-239120?style=for-the-badge&logo=csharp&logoColor=white)](https://learn.microsoft.com/dotnet/csharp/)
[![.NET](https://img.shields.io/badge/.NET-512BD4?style=for-the-badge&logo=dotnet&logoColor=white)](https://dotnet.microsoft.com/)
[![Windows](https://img.shields.io/badge/Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![macOS](https://img.shields.io/badge/macOS-000000?style=for-the-badge&logo=apple&logoColor=white)](https://www.apple.com/macos/)
[![Linux](https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)](https://kernel.org/)

---

Una herramienta práctica para archivos Markdown, código y texto diario. Un toque rápido de `Ctrl+V` sigue pegando normalmente. Todo se ejecuta localmente en tu equipo y nunca se envía nada a la red.

---

## Qué incluye

| Sección | Descripción |
| --- | --- |
| **As a table** (Como tabla) | Aparece cuando lo copiado tiene estructura tabular: tabulaciones, tabla Markdown, CSV o columnas alineadas con espacios. Lo pega como tabla. |
| **Plain text** (Texto plano) | Aparece siempre que haya texto en el portapapeles. Pega el texto sin formato. |
| **As a list** (Como lista) | Aparece cuando el texto tiene varias líneas o viñetas. Pega una viñeta por línea. |
| **Recent copies** (Copias recientes) | Guarda en memoria las últimas 10 copias mientras CtrlWheel está activo (de la más reciente a la más antigua). |
| **Section color** (Color de sección) | Desde el menú del icono en la bandeja del sistema, permite elegir el color de resalte. |
| **Section Transparency** (Transparencia) | Permite ajustar la opacidad del efecto vidrio (1%–100% en macOS; 10%–100% en Windows y Linux). |

Un toque rápido de `Ctrl+V`, los campos de contraseña y los atajos que combinan `Shift`, `Alt` o `Win` no activan la rueda.

<p align="center">
  <img src="docs/screenshots/macos-wheel.png" alt="CtrlWheel mostrando la rueda y la vista previa de lista" width="329" />
</p>

<p align="center">
  <img src="docs/screenshots/macos-recent.png" alt="CtrlWheel mostrando el historial de copias recientes" width="471" />
</p>

<p align="center">
  <img src="docs/screenshots/macos-color.png" alt="Selector de color de sección" width="360" />
  <img src="docs/screenshots/macos-transparency.png" alt="Control de transparencia de sección" width="360" />
</p>

---

## Instalación y uso

### Linux (X11)

Requiere una sesión **X11** (o XWayland). Wayland puro no permite capturar el atajo global `Ctrl+V`.

Este fork mejora la versión de Linux con:
- Rueda translúcida nativa en **GTK3 + Cairo**.
- Icono de bandeja nativo con **AyatanaAppIndicator3**.
- **Rueda fija al soltar `Ctrl+V`**: mantén `Ctrl+V` (~300 ms) para abrirla, suelta las teclas y haz **clic** en una opción o en cualquier fila de *Recent copies* para pegar (también puedes moverte con `↑`/`↓` y confirmar con `Enter`, o cancelar con `Esc` / clic derecho / clic fuera).
- Filtrado de *auto-repeat* de X11 y bloqueo de instancia única.

#### Opción 1: Instalar desde el Release `.deb` (Debian / Ubuntu)

Descarga **`ctrlwheel_1.3.0_all.deb`** desde [Releases de este fork](https://github.com/mendozalz/ctrl_wheel/releases/latest) e instálalo:

```bash
sudo apt install ./ctrlwheel_1.3.0_all.deb
ctrlwheel &
```

#### Opción 2: Compilar el paquete `.deb` desde el código fuente

```bash
git clone https://github.com/mendozalz/ctrl_wheel.git
cd ctrl_wheel
bash linux/build-deb.sh
sudo apt install ./dist/ctrlwheel_1.3.0_all.deb
ctrlwheel &
```

#### Opción 3: Ejecutar directamente desde el código fuente

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 xclip python3-venv
bash linux/run.sh
```

El icono aparecerá en la bandeja del sistema.

---

### Windows 10 y 11

El mismo ejecutable `CtrlWheel.exe` funciona en Windows 10 y Windows 11. Al abrirlo se ejecuta en la bandeja del sistema sin ventanas visibles (y ofrece la opción *Start with Windows* en el menú del icono).

#### Compilar `CtrlWheel.exe` desde este repositorio

Requisitos en Windows:
- [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0) (con soporte de escritorio para Windows).

Pasos en PowerShell o terminal:

```powershell
git clone https://github.com/mendozalz/ctrl_wheel.git
cd ctrl_wheel
dotnet publish src/CtrlWheel/CtrlWheel.csproj -c Release -o publish
```

Esto genera un único ejecutable autocontenido en **`publish\CtrlWheel.exe`** (`win-x64`, con .NET incluido, listo para ejecutar sin instalar nada adicional).

> También puedes descargar compilaciones previas oficiales desde los [releases del repositorio original](https://github.com/Duneholy/ctrl_wheel/releases).

---

### macOS

En macOS el atajo es `Command+V`. Mantén `Command+V` un instante más para abrir la rueda; haz clic en una sección o en el botón central **Paste** para pegar, o pulsa `Esc` para cancelar.

1. Descarga **`CtrlWheel-1.3.0.dmg`** desde [Releases del repositorio original](https://github.com/Duneholy/ctrl_wheel/releases/latest) (compatible con Apple Silicon e Intel).
2. Abre el archivo `.dmg` y ejecuta **`Install CtrlWheel.command`**.
3. Activa **CtrlWheel** en **Privacidad y seguridad → Accesibilidad** y **Supervisión de entrada (Input Monitoring)**.

---

## Estructura del proyecto

```text
src/CtrlWheel/       # Windows 10 y 11 (C# / .NET / WPF)
desktop/             # macOS (Electron)
linux/               # Linux X11 (Python / GTK3 / AyatanaAppIndicator3 / build-deb.sh)
shared/              # Lógica compartida y rueda GTK3+Cairo para Linux
```

La configuración se guarda localmente en:
- **Windows:** `%APPDATA%\CtrlWheel`
- **macOS:** `~/Library/Application Support/CtrlWheel`
- **Linux:** `~/.config/CtrlWheel`

Las copias recientes viven únicamente en memoria mientras el programa está en ejecución.

---

## Créditos y Licencia

Proyecto creado originalmente por **Yury Mikhno** en [Duneholy/ctrl_wheel](https://github.com/Duneholy/ctrl_wheel).

[MIT](LICENSE) © Yury Mikhno, 2026

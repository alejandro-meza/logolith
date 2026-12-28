export default {
  out: "output/mapas/arquitectura-mapa.html",
  lang: "en",
  title: "logolith architecture",
  eyebrow: "logolith · interactive map",
  lead: "The CLI separates art creation, palette selection and coloring from export. Pick a flow to isolate how a person or an automation works.",
  chips: ["<b>2</b> ways to use it", "<b>8</b> domain modules", "<b>6</b> output artifacts"],
  svgLabel: "logolith architecture: people and agents enter the CLI, which coordinates the wizard or the commands and generates versioned resources.",
  minWidth: 1080,

  legend: [
    { cls: "client", name: "Boundary", desc: "people, agents and target project" },
    { cls: "control", name: "Orchestration", desc: "CLI and modules that coordinate the flow" },
    { cls: "policy", name: "Decisions", desc: "art, palettes and coloring rules" },
    { cls: "data", name: "Artifacts", desc: "manifests and resources that are versioned" },
  ],
  hint: "Each edge represents a call or an artifact that passes from one stage to another.",
  origin: "Derived from <code>logolith/</code>, <code>resources/show_variants.py</code> and <code>README.md</code>.",
  homeTitle: "Pick a flow or a module",
  homeIntro: "<p>The diagram reads top to bottom. The cards detail the responsibility, status and file that lets you verify each piece.</p>",
  notes: [
    {
      cls: "control",
      title: "Usage contract",
      body: "Subcommands are the stable contract for agents. Running <code>logolith</code> with no arguments from a TTY opens the wizard for people.",
    },
    {
      cls: "data",
      title: "Intentional parity",
      body: "The exported module embeds the chosen coloring mode. That way the logo you preview and the one that runs in the target CLI share the same logic.",
    },
  ],

  mermaid: `---
config:
  theme: base
  themeVariables:
    fontFamily: "ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: 15px
    lineColor: "#5b6774"
    textColor: "#f7f9f9"
    titleColor: "#9aa8b5"
    nodeTextColor: "#f7f9f9"
    clusterBkg: "transparent"
    clusterBorder: "#39404a"
    edgeLabelBackground: "#16181c"
  flowchart:
    curve: basis
    nodeSpacing: 40
    rankSpacing: 50
    padding: 10
---
flowchart TB
    PERSON((Person))
    AGENT((Agent))
    ADAPTER["Agent adapter"]

    subgraph ENTRY["Input"]
        direction LR
        CLI["cli.py · Typer"]
        WIZARD["wizard.py · wizard"]
        SHEET["sheet · variants"]
        EJECT["eject · export"]
    end

    subgraph DOMAIN["Domain"]
        direction LR
        ART["art.py · figlet"]
        PALETTE["palettes.py · ramps"]
        COLOR["colorize.py · modes"]
        SCAFFOLD["scaffold.py · Python"]
        BASHGEN["bash_scaffold.py · Bash"]
        SPANS["spans.py · resolved colors"]
        NATIVEGEN["Rust, JS, TS, Go, C, C#, PowerShell, JSON"]
        RUNTIME["runtime.py · render API"]
    end

    subgraph OUTPUT["Versioned output"]
        direction LR
        MANIFEST[("JSON manifest")]
        LOGO[("logo/logo.txt")]
        MODULE[("logo/#95;#95;init#95;#95;.py")]
        SCRIPT[("logo/logo.sh")]
        NATIVE[("source file or JSON")]
        GUIDE[("logo/README.md")]
    end

    PERSON --> CLI
    AGENT --> ADAPTER
    ADAPTER --> CLI
    CLI --> WIZARD
    CLI --> SHEET
    CLI --> EJECT
    WIZARD --> ART
    WIZARD --> PALETTE
    WIZARD --> COLOR
    WIZARD --> SCAFFOLD
    WIZARD --> SHEET
    SHEET --> ART
    SHEET --> PALETTE
    SHEET --> COLOR
    SHEET --> MANIFEST
    MANIFEST --> EJECT
    EJECT --> ART
    EJECT --> SCAFFOLD
    SCAFFOLD --> COLOR
    EJECT --> BASHGEN
    EJECT --> LOGO
    BASHGEN --> COLOR
    BASHGEN --> SCRIPT
    BASHGEN --> GUIDE
    EJECT --> SPANS
    SPANS --> COLOR
    EJECT --> NATIVEGEN
    NATIVEGEN --> NATIVE
    NATIVEGEN --> GUIDE
    MODULE -. optional .-> RUNTIME
    RUNTIME --> ART
    RUNTIME --> COLOR
    SCAFFOLD --> LOGO
    SCAFFOLD --> MODULE
    SCAFFOLD --> GUIDE

    classDef client fill:#241b0e,stroke:#f59e0b,color:#fde68a;
    classDef control fill:#0e1b28,stroke:#1d9bf0,color:#cfe8fb;
    classDef policy fill:#1a1430,stroke:#a78bfa,color:#ddd6fe;
    classDef data fill:#0f1c12,stroke:#22c55e,color:#bbf7d0;
    class PERSON,AGENT,ADAPTER client;
    class CLI,WIZARD,SHEET,EJECT,SCAFFOLD,BASHGEN,SPANS,NATIVEGEN,RUNTIME control;
    class ART,PALETTE,COLOR policy;
    class MANIFEST,LOGO,MODULE,SCRIPT,NATIVE,GUIDE data;
`,

  nodes: {
    PERSON: {
      layer: "client",
      title: "Person",
      role: "Starts guided generation from an interactive terminal.",
      status: "guided flow user",
      refs: ["README.md", "logolith/wizard.py"],
    },
    AGENT: {
      layer: "client",
      title: "Agent",
      role: "Automates decisions through explicit arguments, without depending on a TTY.",
      status: "programmatic consumer",
      refs: ["resources/show_variants.py", "logolith/cli.py"],
    },
    ADAPTER: {
      layer: "client",
      title: "Agent adapter",
      role: "Translates the call with arguments into the <code>logolith sheet</code> subcommand and can write a manifest.",
      impl: "Python · resources/show_variants.py",
      status: "compatibility for automation",
      refs: ["resources/show_variants.py"],
    },
    CLI: {
      layer: "control",
      title: "CLI",
      role: "Exposes the subcommands and decides between non-interactive help or the wizard when it receives no arguments.",
      impl: "Typer + Rich",
      status: "entry point",
      refs: ["logolith/cli.py", "logolith/__main__.py"],
      warn: "Guided mode requires TTY input and output; in a pipe it shows help so you do not pick colors blindly.",
    },
    WIZARD: {
      layer: "control",
      title: "Interactive wizard",
      role: "Guides text, font, colors, mode, orientation and export, showing previews before confirming writes.",
      impl: "questionary + Rich",
      status: "flow for people",
      refs: ["logolith/wizard.py"],
      change: "Replaces the generic menu with a flow that teaches the options before asking for a choice.",
    },
    SHEET: {
      layer: "control",
      title: "Variant sheet",
      role: "Builds the font × palette × mode matrix, numbers it and lets you persist the mapping of a choice.",
      impl: "logolith.sheet",
      status: "comparison contract",
      refs: ["logolith/sheet.py", "logolith/cli.py"],
    },
    EJECT: {
      layer: "control",
      title: "Export",
      role: "Resolves an explicit or manifest-picked variant and prepares the files that integrate into the target project.",
      impl: "eject subcommand",
      status: "bridge to another repository",
      refs: ["logolith/cli.py"],
    },
    ART: {
      layer: "policy",
      title: "ASCII art",
      role: "Renders the wordmark with pyfiglet, pads lines to equal width and measures fonts to avoid cutoffs in narrow terminals.",
      impl: "pyfiglet",
      status: "single source of art",
      refs: ["logolith/art.py"],
    },
    PALETTE: {
      layer: "policy",
      title: "Palettes",
      role: "Validates hex, derives ramps, mixes colors and detects colors already present in a project.",
      impl: "logolith.palettes",
      status: "no brand palette of its own",
      refs: ["logolith/palettes.py"],
      warn: "The palette is the target project's identity; the wizard's reference colors are not used as the export default.",
    },
    COLOR: {
      layer: "policy",
      title: "Coloring",
      role: "Applies zones, gradients or noise character by character; the seed makes random mode reproducible.",
      impl: "Rich Text",
      status: "parity between preview and generated module",
      refs: ["logolith/colorize.py"],
    },
    SCAFFOLD: {
      layer: "control",
      title: "Scaffold",
      role: "Builds the integration module with inline fallback and copies the chosen mode's code so it does not depend on logolith at runtime.",
      impl: "logolith.scaffold",
      status: "artifact generator",
      refs: ["logolith/scaffold.py"],
    },
    BASHGEN: {
      layer: "control",
      title: "Bash scaffold",
      role: "Builds <code>logo.sh</code> with each line's colors already resolved by <code>colorize.py</code>, so the gradient logic is not duplicated in Bash.",
      impl: "logolith.bash_scaffold",
      status: "artifact generator",
      refs: ["logolith/bash_scaffold.py"],
      warn: "Only supports <code>vertical</code> mode, which uses one color per line.",
    },
    SPANS: {
      layer: "control",
      title: "Resolved colors",
      role: "Splits the art into spans of text with their color, taken from <code>colorize.py</code>, in 24-bit and in the 256-color palette.",
      impl: "logolith.spans",
      status: "shared by the data exports",
      refs: ["logolith/spans.py"],
    },
    NATIVEGEN: {
      layer: "control",
      title: "Data exports",
      role: "Write the spans as Rust, JavaScript, TypeScript, Go, C, C#, PowerShell or JSON. None of them calculates a color.",
      impl: "logolith.rust_scaffold · js_scaffold · go_scaffold · c_scaffold · csharp_scaffold · powershell_scaffold · json_export",
      status: "artifact generators",
      refs: [
        "logolith/rust_scaffold.py",
        "logolith/js_scaffold.py",
        "logolith/go_scaffold.py",
        "logolith/c_scaffold.py",
        "logolith/csharp_scaffold.py",
        "logolith/powershell_scaffold.py",
        "logolith/json_export.py",
      ],
    },
    RUNTIME: {
      layer: "control",
      title: "Render API",
      role: "Lists fonts and modes and renders without loading the CLI. Exported modules with <code>--runtime</code> use it to swap font or mode.",
      impl: "logolith.runtime",
      status: "versioned public API",
      refs: ["logolith/runtime.py"],
    },
    MANIFEST: {
      layer: "data",
      title: "Manifest",
      role: "Stores the variant number and all parameters so another run can resolve the choice unambiguously.",
      impl: "JSON",
      status: "optional artifact",
      refs: ["logolith/sheet.py"],
    },
    LOGO: {
      layer: "data",
      title: "logo.txt",
      role: "Keeps the uncolored ASCII art as a versioned resource of the target package.",
      status: "exported output",
      refs: ["logolith/logo/logo.txt"],
    },
    MODULE: {
      layer: "data",
      title: "Integration module",
      role: "Reads the resource, applies color and exposes <code>render_logo()</code> for target CLI startup.",
      status: "exported output",
      refs: ["logolith/logo/__init__.py"],
    },
    SCRIPT: {
      layer: "data",
      title: "Bash script",
      role: "Reads <code>logo.txt</code> from its own directory and defines <code>print_logo</code>, with no dependencies.",
      status: "exported output",
      refs: ["logolith/bash_scaffold.py"],
    },
    NATIVE: {
      layer: "data",
      title: "Source file or JSON",
      role: "Carries the art, its colors and its width in a single file with no dependencies. The source files also have a function that prints the logo.",
      status: "exported output",
      refs: ["tests/fixtures/eject/rust_diagonal/mod.rs"],
    },
    GUIDE: {
      layer: "data",
      title: "Integration guide",
      role: "Explains how to integrate the logo and call <code>render_logo()</code> or <code>print_logo</code> only once.",
      status: "exported output",
      refs: ["logolith/logo/README.md"],
    },
  },

  flows: {
    asistido: {
      label: "Guided generation",
      desc: "A person explores options, sees the result and confirms export to the package.",
      steps: [
        { edge: ["PERSON", "CLI"], text: "The person runs <code>logolith</code> from a TTY." },
        { edge: ["CLI", "WIZARD"], text: "With no subcommand, the CLI delegates the interactive flow to the wizard." },
        { edge: ["WIZARD", "ART"], text: "The wizard generates and compares fonts for the chosen text." },
        { edge: ["WIZARD", "SHEET"], text: "Draws the catalog in pages with the same grid as <code>logolith fonts --preview</code>." },
        { edge: ["WIZARD", "PALETTE"], text: "Asks for an explicit ramp and validates it before showing it." },
        { edge: ["WIZARD", "COLOR"], text: "Previews the ramp, modes and orientation." },
        { edge: ["WIZARD", "SCAFFOLD"], text: "After confirmation, gathers the selection to export." },
        { edge: ["SCAFFOLD", "LOGO"], text: "Writes the versioned art to <code>&lt;package&gt;/logo/logo.txt</code>." },
        { edge: ["SCAFFOLD", "MODULE"], text: "Generates the reading and coloring module inside the package." },
        { edge: ["SCAFFOLD", "GUIDE"], text: "Accompanies the output with the integration instructions." },
      ],
    },
    automatizado: {
      label: "Automated selection",
      desc: "An agent prepares comparisons, a person picks a variant and the manifest lets you resolve it later.",
      steps: [
        { edge: ["AGENT", "ADAPTER"], text: "The agent invokes the adapter with text, project, top and manifest path." },
        { edge: ["ADAPTER", "CLI"], text: "The adapter calls the stable <code>logolith sheet</code> contract." },
        { edge: ["CLI", "SHEET"], text: "The CLI builds the requested contact sheet." },
        { edge: ["SHEET", "PALETTE"], text: "Palettes are detected or passed in to form the matrix." },
        { edge: ["SHEET", "ART"], text: "Each font generates the same wordmark as a comparable base." },
        { edge: ["SHEET", "COLOR"], text: "Each mode colors the variant in the real terminal." },
        { edge: ["SHEET", "MANIFEST"], text: "The numbered matrix is persisted as JSON when <code>--manifest</code> is requested." },
        { edge: ["MANIFEST", "EJECT"], text: "<code>eject --manifest --pick</code> resolves the chosen option again." },
        { edge: ["EJECT", "SCAFFOLD"], text: "Export builds the self-contained directory of the target package." },
      ],
    },
    exportacion: {
      label: "Direct export",
      desc: "Explicit parameters also let you generate the target package without going through the comparison sheet.",
      steps: [
        { edge: ["CLI", "EJECT"], text: "The <code>eject</code> subcommand takes font, colors, mode and explicit destinations." },
        { edge: ["EJECT", "ART"], text: "Renders the wordmark when it does not come resolved from a manifest." },
        { edge: ["EJECT", "SCAFFOLD"], text: "The scaffold turns the configuration into integration code." },
        { edge: ["SCAFFOLD", "COLOR"], text: "Takes the source code of the chosen mode and embeds it verbatim in the module." },
        { edge: ["SCAFFOLD", "LOGO"], text: "The art resource is ready to package." },
        { edge: ["SCAFFOLD", "MODULE"], text: "The render code is self-contained in the target package." },
        { edge: ["SCAFFOLD", "GUIDE"], text: "The guide explains how to enable the logo from the target CLI." },
      ],
    },
    bash: {
      label: "Bash export",
      desc: "With <code>--format bash</code>, the target is a Bash CLI and does not need Python.",
      steps: [
        { edge: ["CLI", "EJECT"], text: "<code>eject --format bash</code> takes font, colors and destinations." },
        { edge: ["EJECT", "ART"], text: "Renders the wordmark with the chosen font." },
        { edge: ["EJECT", "BASHGEN"], text: "Passes the art and palette to the Bash generator." },
        { edge: ["BASHGEN", "COLOR"], text: "Resolves each line's color with the same code as the sheet." },
        { edge: ["BASHGEN", "SCRIPT"], text: "Writes the colors to <code>logo.sh</code>, in 24-bit and 256." },
        { edge: ["EJECT", "LOGO"], text: "Saves the art next to the script." },
        { edge: ["BASHGEN", "GUIDE"], text: "The guide shows how to load the script and call <code>print_logo</code>." },
      ],
    },
    datos: {
      label: "Export to other languages",
      desc: "With <code>--format rust</code>, <code>javascript</code>, <code>typescript</code>, <code>go</code>, <code>c</code>, <code>csharp</code>, <code>powershell</code> or <code>json</code>, the target receives the art with its colors resolved.",
      steps: [
        { edge: ["CLI", "EJECT"], text: "<code>eject --format</code> takes the language, font, colors and mode." },
        { edge: ["EJECT", "ART"], text: "Renders the wordmark with the chosen font." },
        { edge: ["EJECT", "SPANS"], text: "Asks for the art split into spans of a single color." },
        { edge: ["SPANS", "COLOR"], text: "Resolves the colors with the same code as the sheet." },
        { edge: ["EJECT", "NATIVEGEN"], text: "Passes the spans to the template of the language." },
        { edge: ["NATIVEGEN", "NATIVE"], text: "Writes one file with the data and the printing function." },
        { edge: ["NATIVEGEN", "GUIDE"], text: "The guide shows how to print the logo and how to draw the data by hand." },
      ],
    },
  },
};

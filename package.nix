# toggleX for Linda, the screen reader of Sona Linux (NixOS), which is NVDA's
# own source brought to Linux.
#
#   share/linda/addons/toggleX   the add-on, as Linda wants it
#   bin/togglex-linda-setup      puts it into the add-ons of the person who
#                                runs it, updates it, or takes it out
#
#   pkgs.callPackage ./package.nix { }
{
  lib,
  stdenvNoCC,
  copyDesktopItems,
  desktop-file-utils,
  gobject-introspection,
  gtk3,
  makeDesktopItem,
  python3,
  wrapGAppsHook3,
}:

let
  version = lib.removePrefix "version = " (
    lib.findFirst (lib.hasPrefix "version = ") (throw "addon/manifest.ini names no version") (
      lib.splitString "\n" (builtins.readFile ./addon/manifest.ini)
    )
  );
in
stdenvNoCC.mkDerivation {
  pname = "togglex-linda";
  inherit version;

  src = lib.fileset.toSource {
    root = ./.;
    fileset = lib.fileset.unions [
      ./LICENSE
      ./addon
      ./linux
    ];
  };

  strictDeps = true;
  nativeBuildInputs = [
    copyDesktopItems
    desktop-file-utils
    gobject-introspection
    python3
    wrapGAppsHook3
  ];
  buildInputs = [
    gtk3
    (python3.withPackages (packages: [ packages.pygobject3 ]))
  ];

  dontConfigure = true;
  dontBuild = true;

  desktopItems = [
    (makeDesktopItem {
      name = "togglex-linda-setup";
      desktopName = "Add toggleX to Linda";
      comment = "Puts the add-on toggleX into the screen reader Linda, or updates it";
      exec = "togglex-linda-setup --window";
      icon = "preferences-desktop-accessibility";
      categories = [
        "Utility"
        "Accessibility"
      ];
    })
  ];

  facts = builtins.toJSON {
    addon = "toggleX";
    title = "toggleX";
    command = "togglex-linda-setup";
    inherit version;
    source = "@out@/share/linda/addons/toggleX";
    after = "Then press Linda+0, and after it one more key, such as H for headings.";
    kept = "Your saved synthesizers stay in the file toggleX.json in Linda's settings folder.";
  };
  passAsFile = [ "facts" ];

  installPhase = ''
    runHook preInstall
    mkdir -p $out/bin $out/share/linda/addons $out/share/linda/setup $out/share/doc/togglex
    python3 linux/make_addon.py $out/share/linda/addons/toggleX
    substitute "$factsPath" $out/share/linda/setup/togglex.json --subst-var out
    substitute linux/linda_setup.py $out/bin/togglex-linda-setup \
      --replace-fail '@facts@' "$out/share/linda/setup/togglex.json"
    chmod 755 $out/bin/togglex-linda-setup
    cp LICENSE linux/README.md $out/share/doc/togglex/
    runHook postInstall
  '';

  doInstallCheck = true;
  installCheckPhase = ''
    runHook preInstallCheck
    python3 linux/tests/test_setup.py $out togglex-linda-setup
    desktop-file-validate $out/share/applications/*.desktop
    runHook postInstallCheck
  '';

  meta = {
    description = "Add-on for the screen reader Linda: common settings with two keys, and thirteen saved voices to switch between";
    longDescription = ''
      Press Linda+0 and then one more key. A letter turns the reporting of
      headings, links, lists, tables, line indentation, positions, shortcuts and
      more on or off, with a high beep for on and a low beep for off. A digit
      loads a saved synthesizer with its voice, variant, rate, pitch and volume.

      toggleX was written for NVDA by Tyler Spivey and Erion, and is maintained
      by Josh Kennedy. The command togglex-linda-setup, or the menu entry "Add
      toggleX to Linda", puts it into the add-ons of the person who runs it.
    '';
    homepage = "https://github.com/joshknnd1982/toggleX";
    changelog = "https://github.com/joshknnd1982/toggleX/blob/main/CHANGELOG.md";
    license = lib.licenses.gpl2Only;
    platforms = [ "x86_64-linux" ];
    mainProgram = "togglex-linda-setup";
  };
}

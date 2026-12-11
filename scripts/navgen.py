"""Navigation code generation for rn-project-architect: native stack + tabs/drawer, React Navigation or Expo Router."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from blueprint import (
    FLOWS,
    MARK_TS,
    Container,
    Leaf,
    build_layout,
    containers_of,
    entry_screen,
    expo_route_file,
    kebab,
    leaves_with_chain,
    nav_kinds,
    params_of,
    pascal,
    route_name,
    screens_in,
    ts_string,
    unplaced_screens,
)

# Labels come from the BRD; icons only from a design (none invented).
TAB_OPTIONS = "const TAB_OPTIONS = { headerShown: false, tabBarIcon: () => null, tabBarIconStyle: { display: 'none' } } as const;\n"
DRAWER_OPTIONS = "// The drawer header provides the menu button; titles come from the BRD labels.\nconst DRAWER_OPTIONS = { headerShown: true } as const;\n"


class Writer(Protocol):
    def put(self, rel: str, content: str, generated: bool = False) -> None: ...


def feature_imports(screens: list[dict]) -> str:
    by_feature: dict[str, list[str]] = {}
    for s in screens:
        by_feature.setdefault(s["feature"], []).append(s["component"])
    return "".join(
        f"import {{ {', '.join(sorted(set(cs)))} }} from '@/features/{f}';\n" for f, cs in sorted(by_feature.items())
    )


def param_row(screen: dict) -> str:
    params = params_of(screen)
    if not params:
        return f"  {route_name(screen)}: undefined;"
    fields = "; ".join(f"{n}{'?' if o else ''}: {t}" for n, t, o in params)
    return f"  {route_name(screen)}: {{ {fields} }};"


def nested_args(path: list[str]) -> str:
    head, *rest = path
    return f"{{ screen: '{head}'" + (f", params: {nested_args(rest)}" if rest else "") + " }"


def param_placeholders(screen: dict) -> str:
    """`{ storeId }` style object for the screen's required params (docs examples)."""
    names = [n for n, _, optional in params_of(screen) if not optional]
    return "{ " + ", ".join(names) + " }" if names else ""


def rn_navigate_call(bp: dict, screen: dict) -> str:
    """Type-correct `navigate(...)` from anywhere in the app flow, using the nested form inside tabs/drawer."""
    layout = build_layout(bp, screen["flow"])
    params = param_placeholders(screen)
    name = route_name(screen)
    for chain, leaf in leaves_with_chain(layout) if layout else []:
        if any(s["id"] == screen["id"] for s in leaf.screens):
            path = [c.route for c in chain] + [leaf.route] + ([name] if leaf.is_stack else [])
            inner = f"{{ screen: '{path[-1]}'" + (f", params: {params}" if params else "") + " }"
            for route in reversed(path[1:-1]):
                inner = f"{{ screen: '{route}', params: {inner} }}"
            return f"navigation.navigate('{path[0]}', {inner})"
    return f"navigation.navigate('{name}'" + (f", {params})" if params else ")")


def expo_push_call(screen: dict) -> str:
    required = [n for n, _, optional in params_of(screen) if not optional]
    pattern = f"/{kebab(route_name(screen))}" + "".join(f"/[{n}]" for n in required)
    params = param_placeholders(screen)
    return f"router.push({{ pathname: '{pattern}'" + (f", params: {params}" if params else "") + " })"


# ================================================================ React Navigation

class RNGen:
    def __init__(self, bp: dict) -> None:
        self.bp = bp
        self.adapters: list[str] = []
        self.components: list[str] = []
        self.navigators: list[str] = []
        self.types: list[str] = []
        self.kinds: set[str] = set()

    def screen_component(self, screen: dict, param_list: str) -> str:
        if not params_of(screen):
            return screen["component"]
        name = f"{route_name(screen)}Route"
        self.adapters.append(
            f"const {name} = ({{ route }}: {{ route: RouteProp<{param_list}, '{route_name(screen)}'> }}) => (\n"
            f"  <{screen['component']} {{...route.params}} />\n);\n"
        )
        return name

    def stack_rows(self, var: str, screens: list[dict], param_list: str, indent: str) -> str:
        return "".join(
            f"{indent}<{var}.Screen name=\"{route_name(s)}\" component={{{self.screen_component(s, param_list)}}} />\n"
            for s in screens
        )

    def leaf_stack(self, leaf: Leaf) -> str:
        var, plist = leaf.route, f"{leaf.route}ParamList"
        self.types.append(f"export type {plist} = {{\n" + "\n".join(param_row(s) for s in leaf.screens) + "\n};\n")
        self.navigators.append(f"const {var} = createNativeStackNavigator<{plist}>();\n")
        rows = self.stack_rows(var, leaf.screens, plist, "    ")
        self.components.append(
            f"const {var}Navigator = () => (\n"
            f"  <{var}.Navigator initialRouteName=\"{route_name(leaf.screens[0])}\" screenOptions={{SCREEN_OPTIONS}}>\n"
            f"{rows}  </{var}.Navigator>\n);\n"
        )
        return f"{var}Navigator"

    def container(self, c: Container) -> str:
        self.kinds.add(c.kind)
        var, plist = c.route, f"{c.route}ParamList"
        rows, type_rows = [], []
        for item in c.items:
            if isinstance(item, Container):
                component = self.container(item)
                type_rows.append(f"  {item.route}: NavigatorScreenParams<{item.route}ParamList>;")
            elif item.is_stack:
                component = self.leaf_stack(item)
                type_rows.append(f"  {item.route}: NavigatorScreenParams<{item.route}ParamList>;")
            else:
                component = self.screen_component(item.screens[0], plist)
                type_rows.append(param_row(item.screens[0]))
            rows.append(f"    <{var}.Screen name=\"{item.route}\" component={{{component}}} options={{{{ title: {ts_string(item.label)} }}}} />\n")
        factory = "createBottomTabNavigator" if c.kind == "tabs" else "createDrawerNavigator"
        options = "TAB_OPTIONS" if c.kind == "tabs" else "DRAWER_OPTIONS"
        self.types.append(f"export type {plist} = {{\n" + "\n".join(type_rows) + "\n};\n")
        self.navigators.append(f"const {var} = {factory}<{plist}>();\n")
        self.components.append(
            f"const {var}Navigator = () => (\n  <{var}.Navigator screenOptions={{{options}}}>\n"
            f"{''.join(rows)}  </{var}.Navigator>\n);\n"
        )
        return f"{var}Navigator"

    def flow_stack(self, flow: str, indent: str) -> tuple[str, str] | None:
        """Returns (stack variable, JSX navigator) for a flow."""
        if not screens_in(self.bp, flow):
            return None
        var, plist = f"{pascal(flow)}Stack", f"{pascal(flow)}StackParamList"
        layout = build_layout(self.bp, flow)
        rows, type_rows = "", []
        if layout:
            component = self.container(layout)
            rows += f"{indent}  <{var}.Screen name=\"{layout.route}\" component={{{component}}} />\n"
            type_rows.append(f"  {layout.route}: NavigatorScreenParams<{layout.route}ParamList>;")
            initial = layout.route
        else:
            initial = route_name(entry_screen(self.bp, flow))
        rest = unplaced_screens(self.bp, flow)
        rows += self.stack_rows(var, rest, plist, indent + "  ")
        type_rows += [param_row(s) for s in rest]
        self.types.append(f"export type {plist} = {{\n" + "\n".join(type_rows) + "\n};\n")
        self.navigators.append(f"const {var} = createNativeStackNavigator<{plist}>();\n")
        jsx = (
            f"{indent}<{var}.Navigator initialRouteName=\"{initial}\" screenOptions={{SCREEN_OPTIONS}}>\n"
            f"{rows}{indent}</{var}.Navigator>\n"
        )
        return plist, jsx


def gen_react_navigation(bp: dict, w: Writer) -> None:
    g = RNGen(bp)
    public = g.flow_stack("public", "      ")
    app = g.flow_stack("app", "    ")
    lists = [p[0] for p in (public, app) if p]

    needs_nested = bool(build_layout(bp, "public") or build_layout(bp, "app"))
    type_imports = "import type { NavigatorScreenParams } from '@react-navigation/native';\n\n" if needs_nested else ""
    w.put(
        "src/navigation/types.ts",
        f"{MARK_TS}\n{type_imports}" + "\n".join(g.types)
        + "\ndeclare global {\n  namespace ReactNavigation {\n"
        f"    interface RootParamList extends {', '.join(lists)} {{}}\n  }}\n}}\n",
        generated=True,
    )

    body = "  const status = useSessionStatus();\n  // Keep the splash/blank frame until the stored session has been checked.\n"
    body += "  if (status === 'unknown') return null;\n"
    if public:
        body += "  if (status === 'signedOut') {\n    return (\n" + public[1] + "    );\n  }\n"
    body += "  return (\n" + app[1] + "  );\n"

    imports = ["import { createNativeStackNavigator } from '@react-navigation/native-stack';"]
    if "tabs" in g.kinds:
        imports.insert(0, "import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';")
    if "drawer" in g.kinds:
        imports.insert(0, "import { createDrawerNavigator } from '@react-navigation/drawer';")
    if g.adapters:
        imports.append("import type { RouteProp } from '@react-navigation/native';")
    imports.sort(key=lambda line: line.split("from ")[1])
    options = "// Headers stay off until a design defines them (no invented chrome).\nconst SCREEN_OPTIONS = { headerShown: false } as const;\n"
    if "tabs" in g.kinds:
        options += TAB_OPTIONS
    if "drawer" in g.kinds:
        options += DRAWER_OPTIONS
    adapters = (
        "\n// Screens take typed props, not navigation objects: these adapters unwrap route params.\n" + "".join(g.adapters)
        if g.adapters else ""
    )
    all_screens = screens_in(bp, "public") + screens_in(bp, "app")
    w.put(
        "src/navigation/RootNavigator.tsx",
        f"{MARK_TS}\n" + "\n".join(imports) + "\n\n"
        f"import {{ useSessionStatus }} from '@/core/session/sessionStore';\n{feature_imports(all_screens)}\n"
        f"import type {{ {', '.join(sorted({t.split(' = ')[0].replace('export type ', '') for t in g.types}))} }} from './types';\n\n"
        f"{options}\n{''.join(g.navigators)}{adapters}\n{''.join(c + chr(10) for c in g.components)}"
        f"export const RootNavigator = () => {{\n{body}}};\n",
        generated=True,
    )
    gen_rn_app(bp, w)
    gen_rn_test(bp, w)


def gen_rn_app(bp: dict, w: Writer) -> None:
    drawer = "drawer" in nav_kinds(bp)
    gesture_import = "import { StyleSheet } from 'react-native';\nimport { GestureHandlerRootView } from 'react-native-gesture-handler';\n" if drawer else ""
    app = (
        "export const App = () => (\n  <GestureHandlerRootView style={styles.root}>\n    <AppProviders>\n      <AppNavigation />\n"
        "    </AppProviders>\n  </GestureHandlerRootView>\n);\n\nconst styles = StyleSheet.create({ root: { flex: 1 } });\n"
        if drawer else
        "export const App = () => (\n  <AppProviders>\n    <AppNavigation />\n  </AppProviders>\n);\n"
    )
    w.put(
        "src/app/App.tsx",
        f"""{MARK_TS}
import {{ createNavigationContainerRef, NavigationContainer }} from '@react-navigation/native';
import {{ useRef }} from 'react';
{gesture_import}
import {{ analytics }} from '@/core/monitoring/analytics';
import {{ AppProviders }} from '@/core/providers/AppProviders';
import {{ useNavigationTheme }} from '@/core/theme/useTheme';
import {{ RootNavigator }} from '@/navigation/RootNavigator';

/** Also for navigating outside components (e.g. from a notification handler). */
export const navigationRef = createNavigationContainerRef<ReactNavigation.RootParamList>();

/** Themed navigation container that reports each screen change to analytics. */
const AppNavigation = () => {{
  const theme = useNavigationTheme();
  const currentScreen = useRef<string | undefined>(undefined);
  const trackScreen = () => {{
    const name = navigationRef.getCurrentRoute()?.name;
    if (!name || name === currentScreen.current) return;
    currentScreen.current = name;
    analytics.screen(name);
  }};
  return (
    <NavigationContainer ref={{navigationRef}} theme={{theme}} onReady={{trackScreen}} onStateChange={{trackScreen}}>
      <RootNavigator />
    </NavigationContainer>
  );
}};

{app}""",
        generated=True,
    )


def gen_rn_test(bp: dict, w: Writer) -> None:
    pub_entry, app_entry = entry_screen(bp, "public"), entry_screen(bp, "app")
    layout = build_layout(bp, "app")
    sign_in = "    await act(() => useSessionStore.getState().signIn({ accessToken: 'test-token' }));\n" if pub_entry else ""
    lines = [
        MARK_TS,
        "import { createNavigationContainerRef, NavigationContainer } from '@react-navigation/native';",
        "import { act, render, waitFor } from '@testing-library/react-native';\n",
        "import { AppProviders } from '@/core/providers/AppProviders';",
        "import { useSessionStore } from '@/core/session/sessionStore';",
        "import { RootNavigator } from '@/navigation/RootNavigator';\n",
        "// `await render` works with React Native Testing Library 13 (sync) and 14 (async).",
        "const renderApp = async () => {",
        "  const navigationRef = createNavigationContainerRef<ReactNavigation.RootParamList>();",
        "  // Restore the session first so the provider's startup restore causes no update outside act().",
        "  await useSessionStore.getState().hydrate();",
        "  await render(\n    <AppProviders>\n      <NavigationContainer ref={navigationRef}>\n        <RootNavigator />\n"
        "      </NavigationContainer>\n    </AppProviders>,\n  );",
        "  return navigationRef;",
        "};\n",
        "describe('navigation', () => {",
        "  beforeEach(async () => {",
        "    await useSessionStore.getState().signOut();",
        "    useSessionStore.setState({ status: 'unknown' });",
        "  });\n",
    ]
    if pub_entry:
        lines += [
            "  it('starts on the public entry and switches to the app flow after sign-in', async () => {",
            "    const navigation = await renderApp();",
            f"    await waitFor(() => expect(navigation.getCurrentRoute()?.name).toBe('{route_name(pub_entry)}'));",
            sign_in.rstrip("\n"),
            f"    await waitFor(() => expect(navigation.getCurrentRoute()?.name).toBe('{route_name(app_entry)}'));",
            "  });\n",
        ]
    roots = ([layout.route] if layout else []) + [route_name(s) for s in unplaced_screens(bp, "app")]
    lines += [
        "  it('registers the app flow routes from the blueprint', async () => {",
        "    const navigation = await renderApp();",
        f"{sign_in}    await waitFor(() => expect(navigation.getCurrentRoute()?.name).toBe('{route_name(app_entry)}'));",
        f"    expect([...(navigation.getRootState()?.routeNames ?? [])].sort()).toEqual([{', '.join(repr(r) for r in sorted(roots))}]);",
        "  });",
    ]
    if layout:
        lines += ["", "  it('opens every tab and drawer item', async () => {", "    const navigation = await renderApp();",
                  f"{sign_in}    await waitFor(() => expect(navigation.isReady()).toBe(true));"]
        for chain, leaf in leaves_with_chain(layout):
            path = [c.route for c in chain] + [leaf.route] + ([route_name(leaf.screens[0])] if leaf.is_stack else [])
            head, rest = path[0], path[1:]
            lines += [
                f"    await act(() => navigation.navigate('{head}', {nested_args(rest)}));",
                f"    expect(navigation.getCurrentRoute()?.name).toBe('{route_name(leaf.screens[0])}');",
            ]
        lines.append("  });")
    param_screen = next((s for s in unplaced_screens(bp, "app") if params_of(s)), None)
    if param_screen:
        values = {"string": "'1'", "number": "1", "boolean": "true"}
        args = ", ".join(f"{n}: {values[t]}" for n, t, o in params_of(param_screen) if not o) or \
            ", ".join(f"{n}: {values[t]}" for n, t, _ in params_of(param_screen)[:1])
        name = route_name(param_screen)
        lines += [
            "",
            "  it('passes typed params to screens', async () => {",
            "    const navigation = await renderApp();",
            f"{sign_in}    await waitFor(() => expect(navigation.isReady()).toBe(true));",
            f"    await act(() => navigation.navigate('{name}', {{ {args} }}));",
            f"    expect(navigation.getCurrentRoute()).toMatchObject({{ name: '{name}', params: {{ {args} }} }});",
            "  });",
        ]
    lines.append("});\n")
    w.put("src/__tests__/navigation.test.tsx", "\n".join(lines), generated=True)
    gen_rn_app_test(bp, w, param_screen)


def start_tab_labels(bp: dict) -> list[str]:
    """Tab labels on screen at the app entry: the root tabs, or tabs that are the drawer's first item."""
    layout = build_layout(bp, "app")
    if layout is None:
        return []
    first = layout.items[0] if layout.items else None
    tabs = layout if layout.kind == "tabs" else first if isinstance(first, Container) and first.kind == "tabs" else None
    return [item.label for item in tabs.items] if tabs else []


def tab_label_asserts(bp: dict) -> list[str]:
    """Labels-only tab bar: every item shows its BRD label as text."""
    return [f"    expect(screen.getAllByText({ts_string(label)})).not.toHaveLength(0);" for label in start_tab_labels(bp)]


def gen_rn_app_test(bp: dict, w: Writer, param_screen: dict | None) -> None:
    pub_entry, app_entry = entry_screen(bp, "public"), entry_screen(bp, "app")
    first = pub_entry or app_entry
    lines = [
        MARK_TS,
        f"import {{ act, render, {'screen, ' if start_tab_labels(bp) else ''}waitFor }} from '@testing-library/react-native';\n",
        "import { App, navigationRef } from '@/app/App';",
        "import { analytics } from '@/core/monitoring/analytics';",
        "import { useSessionStore } from '@/core/session/sessionStore';\n",
        "describe('App', () => {",
        "  it('reports each screen view to analytics by route name, never with params', async () => {",
        "    const trackScreen = jest.spyOn(analytics, 'screen');",
        "    await useSessionStore.getState().hydrate();",
        "    await render(<App />);",
        f"    await waitFor(() => expect(trackScreen).toHaveBeenLastCalledWith('{route_name(first)}'));",
    ]
    if pub_entry:
        lines += [
            "    await act(() => useSessionStore.getState().signIn({ accessToken: 'test-token' }));",
            f"    await waitFor(() => expect(trackScreen).toHaveBeenLastCalledWith('{route_name(app_entry)}'));",
        ]
    lines += tab_label_asserts(bp)
    if param_screen:
        values = {"string": "'1'", "number": "1", "boolean": "true"}
        args = ", ".join(f"{n}: {values[t]}" for n, t, _ in params_of(param_screen))
        name = route_name(param_screen)
        lines += [
            f"    await act(() => navigationRef.navigate('{name}', {{ {args} }}));",
            f"    expect(trackScreen).toHaveBeenLastCalledWith('{name}');",
        ]
    lines += ["  });", "});\n"]
    w.put("src/__tests__/App.test.tsx", "\n".join(lines), generated=True)


# ================================================================ Expo Router

def expo_router_base(project: Path) -> str:
    return "app" if (project / "app").is_dir() and not (project / "src" / "app").is_dir() else "src/app"


def gen_expo_router(bp: dict, w: Writer, project: Path) -> None:
    base = expo_router_base(project)
    pub_entry, app_entry = entry_screen(bp, "public"), entry_screen(bp, "app")
    app_href = f"/{kebab(route_name(app_entry))}"
    pub_href = f"/{kebab(route_name(pub_entry))}" if pub_entry else None
    stack = "<Stack screenOptions={{ headerShown: false }} />"
    session = "import { useSessionStatus } from '@/core/session/sessionStore';\n"
    wait = "  const status = useSessionStatus();\n  if (status === 'unknown') return null;\n"
    drawer = "drawer" in nav_kinds(bp)

    gesture = ("import { StyleSheet } from 'react-native';\nimport { GestureHandlerRootView } from 'react-native-gesture-handler';\n"
               if drawer else "")
    def themed_stack(indent: str) -> str:
        return f"{indent}<ThemeProvider value={{theme}}>\n{indent}  {stack}\n{indent}</ThemeProvider>"

    root = (
        "    <GestureHandlerRootView style={styles.root}>\n      <AppProviders>\n"
        f"{themed_stack('        ')}\n      </AppProviders>\n    </GestureHandlerRootView>"
        if drawer else f"    <AppProviders>\n{themed_stack('      ')}\n    </AppProviders>"
    )
    w.put(
        f"{base}/_layout.tsx",
        f"""{MARK_TS}
import {{ Stack, ThemeProvider, useSegments }} from 'expo-router';
import {{ useEffect }} from 'react';
{gesture}
import {{ analytics }} from '@/core/monitoring/analytics';
import {{ AppProviders }} from '@/core/providers/AppProviders';
import {{ useNavigationTheme }} from '@/core/theme/useTheme';

/** Route pattern without groups, e.g. /store-details/[storeId]: no ids or personal data in analytics. */
const useScreenTracking = () => {{
  const segments = useSegments();
  const screen = `/${{segments.filter((segment) => !segment.startsWith('(')).join('/')}}`;
  useEffect(() => {{
    // `/` is only the redirect route, never a screen the user sees.
    if (screen !== '/') analytics.screen(screen);
  }}, [screen]);
}};

// Headers stay off until a design defines them (no invented chrome).
export default function RootLayout() {{
  const theme = useNavigationTheme();
  useScreenTracking();
  return (
{root}
  );
}}
""" + ("\nconst styles = StyleSheet.create({ root: { flex: 1 } });\n" if drawer else ""),
        generated=True,
    )

    if pub_href:
        w.put(
            f"{base}/index.tsx",
            f"{MARK_TS}\nimport {{ Redirect }} from 'expo-router';\n\n{session}\n"
            f"export default function Index() {{\n{wait}"
            f"  return <Redirect href={{status === 'signedIn' ? '{app_href}' : '{pub_href}'}} />;\n}}\n",
            generated=True,
        )
    else:
        w.put(
            f"{base}/index.tsx",
            f"{MARK_TS}\nimport {{ Redirect }} from 'expo-router';\n\nexport default function Index() {{\n"
            f"  return <Redirect href=\"{app_href}\" />;\n}}\n",
            generated=True,
        )

    for flow in FLOWS:
        if not screens_in(bp, flow):
            continue
        layout = build_layout(bp, flow)
        settings = f"export const unstable_settings = {{ initialRouteName: '{layout.group}' }};\n\n" if layout else ""
        if flow == "public":
            guard = f"  if (status === 'signedIn') return <Redirect href=\"{app_href}\" />;\n"
        elif pub_href:
            guard = f"  // Client-side guard: UX only, not authorization.\n  if (status === 'signedOut') return <Redirect href=\"{pub_href}\" />;\n"
        else:
            guard = None
        if guard:
            content = (f"{MARK_TS}\nimport {{ Redirect, Stack }} from 'expo-router';\n\n{session}\n{settings}"
                       f"export default function {pascal(flow)}Layout() {{\n{wait}{guard}  return {stack};\n}}\n")
        else:
            content = (f"{MARK_TS}\nimport {{ Stack }} from 'expo-router';\n\n{settings}"
                       f"export default function {pascal(flow)}Layout() {{\n  return {stack};\n}}\n")
        w.put(f"{base}/({flow})/_layout.tsx", content, generated=True)
        if layout:
            gen_expo_containers(layout, f"{base}/({flow})", w)

    for s in screens_in(bp, "public") + screens_in(bp, "app"):
        w.put(f"{base}/{expo_route_file(bp, s)}", expo_route_content(s), generated=True)
    gen_expo_test(bp, w, base, pub_href, app_href)


def gen_expo_containers(c: Container, parent_dir: str, w: Writer) -> None:
    directory = f"{parent_dir}/{c.group}"
    component = "Tabs" if c.kind == "tabs" else "Drawer"
    source = "expo-router" if c.kind == "tabs" else "expo-router/drawer"
    options = TAB_OPTIONS if c.kind == "tabs" else DRAWER_OPTIONS
    rows = ""
    for item in c.items:
        if isinstance(item, Container):
            name = item.group
            gen_expo_containers(item, directory, w)
        elif item.is_stack:
            name = f"({item.id})"
            w.put(
                f"{directory}/{name}/_layout.tsx",
                f"{MARK_TS}\nimport {{ Stack }} from 'expo-router';\n\n"
                f"export const unstable_settings = {{ initialRouteName: '{kebab(route_name(item.screens[0]))}' }};\n\n"
                f"export default function {pascal(item.id)}StackLayout() {{\n  return <Stack screenOptions={{{{ headerShown: false }}}} />;\n}}\n",
                generated=True,
            )
        else:
            name = kebab(route_name(item.screens[0]))
        rows += f"      <{component}.Screen name=\"{name}\" options={{{{ title: {ts_string(item.label)} }}}} />\n"
    options_name = options.split(" = ")[0].split()[-1]
    w.put(
        f"{directory}/_layout.tsx",
        f"{MARK_TS}\nimport {{ {component} }} from '{source}';\n\n{options}\n"
        f"export default function {c.route}Layout() {{\n  return (\n    <{component} screenOptions={{{options_name}}}>\n"
        f"{rows}    </{component}>\n  );\n}}\n",
        generated=True,
    )


def expo_route_content(s: dict) -> str:
    params, c = params_of(s), s["component"]
    if not params:
        return f"{MARK_TS}\nexport {{ {c} as default }} from '@/features/{s['feature']}';\n"
    generic = "; ".join(f"{n}{'?' if o else ''}: string" for n, _, o in params)
    props = []
    for n, t, o in params:
        raw = f"params.{n}"
        if t == "number":
            value = f"{raw} === undefined ? undefined : Number({raw})" if o else f"Number({raw})"
        elif t == "boolean":
            value = f"{raw} === undefined ? undefined : {raw} === 'true'" if o else f"{raw} === 'true'"
        else:
            value = raw
        props.append(f"{n}={{{value}}}")
    return (
        f"{MARK_TS}\nimport {{ useLocalSearchParams }} from 'expo-router';\n\n"
        f"import {{ {c} }} from '@/features/{s['feature']}';\n\n"
        "// Route params arrive as strings: convert here so the screen receives typed props.\n"
        f"export default function {route_name(s)}Route() {{\n"
        f"  const params = useLocalSearchParams<{{ {generic} }}>();\n"
        f"  return <{c} {' '.join(props)} />;\n}}\n"
    )


def gen_expo_test(bp: dict, w: Writer, base: str, pub_href: str | None, app_href: str) -> None:
    sign_in = "    await useSessionStore.getState().signIn({ accessToken: 'test-token' });\n" if pub_href else ""
    lines = [
        MARK_TS,
        f"import {{ {'act, ' if pub_href else ''}screen, waitFor }} from '@testing-library/react-native';",
        "import { renderRouter } from 'expo-router/testing-library';\n",
        "import { analytics } from '@/core/monitoring/analytics';",
        "import { useSessionStore } from '@/core/session/sessionStore';\n",
        f"const ROUTES_DIR = './{base}';\n",
        "describe('navigation', () => {",
        "  beforeEach(async () => {",
        "    await useSessionStore.getState().signOut();",
        "    useSessionStore.setState({ status: 'unknown' });",
        "  });\n",
    ]
    if pub_href:
        lines += [
            "  it('redirects to the public entry, then to the app entry after sign-in', async () => {",
            "    await renderRouter(ROUTES_DIR, { initialUrl: '/' });",
            f"    await waitFor(() => expect(screen).toHavePathname('{pub_href}'));",
            "    await act(() => useSessionStore.getState().signIn({ accessToken: 'test-token' }));",
            f"    await waitFor(() => expect(screen).toHavePathname('{app_href}'));",
            "  });\n",
            "  it('guards app routes when signed out', async () => {",
            f"    await renderRouter(ROUTES_DIR, {{ initialUrl: '{app_href}' }});",
            f"    await waitFor(() => expect(screen).toHavePathname('{pub_href}'));",
            "  });",
        ]
    else:
        lines += [
            "  it('opens the app entry', async () => {",
            "    await renderRouter(ROUTES_DIR, { initialUrl: '/' });",
            f"    await waitFor(() => expect(screen).toHavePathname('{app_href}'));",
            "  });",
        ]
    if start_tab_labels(bp):
        lines += [
            "",
            "  it('shows the tab bar with text labels', async () => {",
            f"{sign_in}    await renderRouter(ROUTES_DIR, {{ initialUrl: '{app_href}' }});",
            f"    await waitFor(() => expect(screen).toHavePathname('{app_href}'));",
            *tab_label_asserts(bp),
            "  });",
        ]
    layout = build_layout(bp, "app")
    if layout:
        urls = ", ".join(f"'/{kebab(route_name(leaf.screens[0]))}'" for _, leaf in leaves_with_chain(layout))
        lines += [
            "",
            f"  it.each([{urls}])('opens tab/drawer item %s', async (url) => {{",
            f"{sign_in}    await renderRouter(ROUTES_DIR, {{ initialUrl: url }});",
            "    await waitFor(() => expect(screen).toHavePathname(url));",
            "  });",
        ]
    param_screen = next((s for s in screens_in(bp, "app") if any(not o for _, _, o in params_of(s))), None)
    if param_screen:
        segs = "/".join("1" for _, _, o in params_of(param_screen) if not o)
        url = f"/{kebab(route_name(param_screen))}/{segs}"
        lines += [
            "",
            "  it('resolves dynamic route params', async () => {",
            f"{sign_in}    await renderRouter(ROUTES_DIR, {{ initialUrl: '{url}' }});",
            f"    await waitFor(() => expect(screen).toHavePathname('{url}'));",
            "  });",
        ]
    track_url, pattern = app_href, app_href
    if param_screen:
        track_url = url
        pattern = f"/{kebab(route_name(param_screen))}/" + "/".join(f"[{n}]" for n, _, o in params_of(param_screen) if not o)
    lines += [
        "",
        "  it('reports screen views as route patterns, without ids', async () => {",
        "    const trackScreen = jest.spyOn(analytics, 'screen');",
        f"{sign_in}    await renderRouter(ROUTES_DIR, {{ initialUrl: '{track_url}' }});",
        f"    await waitFor(() => expect(trackScreen).toHaveBeenLastCalledWith('{pattern}'));",
        "  });",
    ]
    lines.append("});\n")
    w.put("src/__tests__/navigation.test.tsx", "\n".join(lines), generated=True)


# ================================================================ jest setup

def gen_jest_setup(bp: dict, w: Writer) -> None:
    drawer = "drawer" in nav_kinds(bp)
    native_nav = (
        "import 'react-native-gesture-handler/jestSetup';\nimport { setUpTests } from 'react-native-reanimated';\n\n"
        "setUpTests();\n\n" if drawer else ""
    )
    # Only when Firebase is chosen: jest.mock of a package that is not installed fails module resolution.
    firebase_mocks = ("""
jest.mock('@react-native-firebase/app', () => ({
  getApps: jest.fn(() => [{ name: '[DEFAULT]' }]),
}));

jest.mock('@react-native-firebase/crashlytics', () => ({
  getCrashlytics: jest.fn(() => ({})),
  log: jest.fn(),
  recordError: jest.fn(),
  setUserId: jest.fn(async () => null),
  setCrashlyticsCollectionEnabled: jest.fn(async () => null),
}));

jest.mock('@react-native-firebase/analytics', () => ({
  getAnalytics: jest.fn(() => ({})),
  logEvent: jest.fn(async () => undefined),
  logScreenView: jest.fn(async () => undefined),
  setUserId: jest.fn(async () => undefined),
  setAnalyticsCollectionEnabled: jest.fn(async () => undefined),
}));
""" if bp.get("firebase") is True else "")
    w.put("jest.setup.ts", f"""{MARK_TS}
// Native modules are replaced with in-memory fakes so tests run without a device.
{native_nav}jest.mock('react-native-safe-area-context', () => jest.requireActual('react-native-safe-area-context/jest/mock').default);

jest.mock('@/core/storage/secureStorage', () => {{
  const entries = new Map<string, string>();
  return {{
    secureStorage: {{
      getItem: jest.fn(async (key: string) => entries.get(key) ?? null),
      setItem: jest.fn(async (key: string, value: string) => {{
        entries.set(key, value);
      }}),
      removeItem: jest.fn(async (key: string) => {{
        entries.delete(key);
      }}),
    }},
  }};
}});
{firebase_mocks}""", generated=True)

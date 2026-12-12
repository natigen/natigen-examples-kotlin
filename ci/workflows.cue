// CI workflows for natigen-examples-kotlin. Edit this file, then run `mise run gen-ci`; the YAML in
// .github/workflows is generated and `mise run check-ci` (also run in CI) fails when it is stale.
package ci

import "strings"

_checkout: {uses: "actions/checkout@v7"}
_mise:     {uses: "jdx/mise-action@v5"}

// Kotlin/Native downloads its compiler and toolchains into ~/.konan; Gradle caches dependencies.
_cache: {
	uses: "actions/cache@v6"
	with: {
		path: """
			~/.konan
			~/.gradle/caches
			~/.gradle/wrapper
			"""
		key:            "${{ runner.os }}-${{ runner.arch }}-gradle-${{ hashFiles('mise.toml', 'examples/kmp-uptime/**/*.gradle.kts', 'examples/kmp-uptime/gradle/wrapper/gradle-wrapper.properties') }}"
		"restore-keys": "${{ runner.os }}-${{ runner.arch }}-gradle-"
	}
}

// Read by ci/generate.sh: one YAML file per workflow.
names: strings.Join([for name, _ in workflows {name}], "\n")

workflows: e2e: {
	name: "E2E"
	on: {
		pull_request:      {}
		workflow_dispatch: {}
	}
	permissions: contents: "read"
	concurrency: {
		group:                "e2e-${{ github.ref }}"
		"cancel-in-progress": true
	}
	jobs: {
		workflows: {
			name:      "Generated workflows are up to date"
			"runs-on": "ubuntu-24.04"
			steps: [
				_checkout,
				_mise,
				{name: "Regenerate and check for drift", run: "mise run check-ci"},
			]
		}
		// Free GitHub-hosted standard runner. natigen 0.1.0 is a macOS arm64 binary, so this is the job
		// that runs natigen -> .def -> Gradle -> executable -> assertion.
		"macos-e2e": {
			name:              "natigen to native executable (macOS arm64)"
			"runs-on":         "macos-15"
			"timeout-minutes": 45
			steps: [
				_checkout,
				_mise,
				_cache,
				{name: "End-to-end test", run: "mise run e2e -- --cross"},
			]
		}
		// The Linux executable is a stub: build it and check that it says so.
		"linux-stub": {
			name:              "Linux stub executable"
			"runs-on":         "ubuntu-24.04"
			"timeout-minutes": 30
			steps: [
				_checkout,
				_mise,
				_cache,
				{
					name:                "Build and run the linuxX64 stub"
					"working-directory": "examples/kmp-uptime"
					run: """
						./gradlew --console=plain :linkDebugExecutableLinuxX64
						output=$(build/bin/linuxX64/debugExecutable/kmp-uptime.kexe)
						echo "$output"
						test "$output" = "not supported on this platform"
						"""
				},
			]
		}
	}
}

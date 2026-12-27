import SwiftUI
import UIKit

/// One selectable font face. `postScriptName` is what `UIFont(name:size:)`,
/// `+[UIFont fontWithName:size:]` and SwiftUI's `.custom(_:size:)` expect.
struct FontChoice: Identifiable, Hashable {
    let family: String
    let postScriptName: String
    var id: String { postScriptName }
}

enum FontCatalog {
    /// Every font face installed in the shared font cache, flattened to its
    /// PostScript names and sorted by family then face.
    static let all: [FontChoice] = {
        var result: [FontChoice] = []
        for family in UIFont.familyNames {
            for name in UIFont.fontNames(forFamilyName: family) {
                if name.hasPrefix(".") { continue }
                result.append(FontChoice(family: family, postScriptName: name))
            }
        }
        return result.sorted { lhs, rhs in
            let byFamily = lhs.family.localizedCaseInsensitiveCompare(rhs.family)
            if byFamily != .orderedSame { return byFamily == .orderedAscending }
            return lhs.postScriptName.localizedCaseInsensitiveCompare(rhs.postScriptName) == .orderedAscending
        }
    }()
}

struct FontPickerView: View {
    @Binding var selectedFont: String
    @Environment(\.dismiss) private var dismiss
    @State private var query = ""

    private var filtered: [FontChoice] {
        let trimmed = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return FontCatalog.all }
        return FontCatalog.all.filter {
            $0.family.localizedCaseInsensitiveContains(trimmed) ||
            $0.postScriptName.localizedCaseInsensitiveContains(trimmed)
        }
    }

    var body: some View {
        List {
            Section {
                Button {
                    selectedFont = ""
                    dismiss()
                } label: {
                    HStack {
                        Text("System default")
                        Spacer()
                        if selectedFont.isEmpty {
                            Image(systemName: "checkmark")
                                .foregroundColor(.blue)
                        }
                    }
                }
                .buttonStyle(.plain)
            }

            Section {
                ForEach(filtered) { choice in
                    Button {
                        selectedFont = choice.postScriptName
                        dismiss()
                    } label: {
                        HStack(alignment: .center) {
                            VStack(alignment: .leading, spacing: 2) {
                                Text(choice.postScriptName)
                                    .font(.custom(choice.postScriptName, size: 18))
                                    .lineLimit(1)
                                Text(choice.family)
                                    .font(.caption2)
                                    .foregroundColor(.secondary)
                                    .lineLimit(1)
                            }
                            Spacer()
                            if selectedFont == choice.postScriptName {
                                Image(systemName: "checkmark")
                                    .foregroundColor(.blue)
                            }
                        }
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain)
                }
            } header: {
                Text("\(filtered.count) fonts")
            }
        }
        .searchable(text: $query, placement: .navigationBarDrawer(displayMode: .always))
        .navigationTitle("Choose font")
        .navigationBarTitleDisplayMode(.inline)
    }
}

struct ContentView: View {
    private enum Phase: Int {
        case idle = 0
        case kaslr = 1
        case exploit = 2
        case find = 3
        case remote = 4        // remotecall'ing... (1/3)
        case done = 5
        case failed = 6
        case remote2 = 7       // remotecall'ing... (2/3)
        case remote3 = 8       // remotecall'ing... (3/3)
    }

    @State private var phase: Phase = .idle
    @AppStorage("selectedFontName") private var fontName: String = ""

    private var title: String {
        switch phase {
        case .idle: return "do it"
        case .failed: return "failed — reboot and try again"
        case .kaslr: return "defeating kASLR..."
        case .exploit: return "running exploit..."
        case .find: return "finding SpringBoard..."
        case .remote: return "remotecalling... (1/3)"
        case .remote2: return "remotecalling... (2/3)"
        case .remote3: return "remotecalling... (3/3)"
        case .done: return "done!"
        }
    }

    private var isEnabled: Bool {
        phase == .idle || phase == .done || phase == .failed
    }

    private var isBlue: Bool {
        phase == .idle || phase == .done
    }

    private var selectedFontLabel: String {
        fontName.isEmpty ? "System default" : fontName
    }

    private func previewFont(size: CGFloat) -> Font {
        fontName.isEmpty ? .system(size: size) : .custom(fontName, size: size)
    }

    var body: some View {
        VStack(spacing: 18) {
            Spacer()

            NavigationLink {
                FontPickerView(selectedFont: $fontName)
            } label: {
                VStack(spacing: 4) {
                    Text("FONT")
                        .font(.caption2)
                        .foregroundColor(.secondary)
                    Text(selectedFontLabel)
                        .font(previewFont(size: 20))
                        .multilineTextAlignment(.center)
                        .padding(.horizontal, 24)
                }
            }
            .disabled(!isEnabled)
            .opacity(isEnabled ? 1 : 0.5)

            Text("The quick brown fox jumps over the lazy dog")
                .font(previewFont(size: 17))
                .multilineTextAlignment(.center)
                .foregroundColor(.secondary)
                .padding(.horizontal, 24)

            Button(action: run) {
                Text(title)
                    .foregroundColor(isBlue ? .blue : .primary)
            }
            .buttonStyle(.plain)
            .disabled(!isEnabled)

            Spacer()

            Text("Restyles SpringBoard text (Home Screen icons, status bar, alerts). Other apps keep their own fonts.")
                .font(.caption2)
                .foregroundColor(.secondary)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 28)
                .padding(.bottom, 8)
        }
        .navigationTitle("Font Changer")
        .navigationBarTitleDisplayMode(.inline)
        .onAppear {
            let args = CommandLine.arguments
            if let index = args.firstIndex(of: "--font"), index + 1 < args.count {
                fontName = args[index + 1]
            }
            if args.contains("--auto-run") {
                // Give the first frame a moment to render before starting.
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
                    run()
                }
            }
        }
    }

    private func run() {
        guard isEnabled else { return }
        phase = .kaslr
        // Long exploit phases: keep the display from sleeping mid-run.
        UIApplication.shared.isIdleTimerDisabled = true
        let chosenFont = fontName
        RemoteCallRunWithFont(chosenFont.isEmpty ? nil : chosenFont) { newPhase in
            DispatchQueue.main.async {
                if let mapped = Phase(rawValue: Int(newPhase.rawValue)) {
                    phase = mapped
                    if mapped == .failed {
                        UIApplication.shared.isIdleTimerDisabled = false
                    } else if mapped == .done {
                        // Drop to the Home Screen so the restyled SpringBoard
                        // UI is what remains on screen, then exit the app.
                        DispatchQueue.main.asyncAfter(deadline: .now() + 1) {
                            UIApplication.shared.perform(
                                NSSelectorFromString("suspend"))
                            DispatchQueue.main.asyncAfter(
                                deadline: .now() + 0.5) {
                                exit(0)
                            }
                        }
                    }
                }
            }
        }
    }
}

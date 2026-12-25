import SwiftUI

private enum ScreenLimits {
    static let maxJSONBytes = 256 * 1024
    static let maxDepth = 64
    static let maxNodes = 2000
}

private struct Screen: Decodable {
    let title: String
    let root: Element
}

private struct Element: Decodable, Identifiable {
    let id: Int
    let kind: String
    let children: [Element]?
    let padding: [CGFloat]?
    let spacing: CGFloat?
    let label, value, role, placeholder, prefix: String?
    let checked, disabled, readonly, secure, numeric, signed, decimal, email, multiline: Bool?
    let limit, target, amount: Int?
}

private enum ScreenValidationError: LocalizedError {
    case missingFile
    case fileTooLarge
    case decodeFailed
    case invalidID(Int)
    case duplicateID(Int)
    case maxDepthExceeded
    case maxNodesExceeded
    case invalidPadding(Int)
    case invalidLimit(Int)

    var errorDescription: String? {
        switch self {
        case .missingFile: return "Missing screen.json resource."
        case .fileTooLarge: return "screen.json exceeds maximum allowed size."
        case .decodeFailed: return "Failed to decode screen.json."
        case .invalidID(let id): return "Invalid element id: \(id)."
        case .duplicateID(let id): return "Duplicate element id: \(id)."
        case .maxDepthExceeded: return "Screen tree exceeds maximum depth of \(ScreenLimits.maxDepth)."
        case .maxNodesExceeded: return "Screen tree exceeds maximum node count of \(ScreenLimits.maxNodes)."
        case .invalidPadding(let id): return "Element \(id) padding must contain 4 finite non-negative numbers."
        case .invalidLimit(let id): return "Element \(id) limit must be non-negative."
        }
    }
}

private func validateAndCollectInitial(
    _ root: Element
) throws -> [Int: String] {
    var seenIDs = Set<Int>()
    var initial = [Int: String]()
    var nodeCount = 0

    func visit(_ item: Element, depth: Int) throws {
        if depth > ScreenLimits.maxDepth {
            throw ScreenValidationError.maxDepthExceeded
        }
        nodeCount += 1
        if nodeCount > ScreenLimits.maxNodes {
            throw ScreenValidationError.maxNodesExceeded
        }
        if item.id <= 0 {
            throw ScreenValidationError.invalidID(item.id)
        }
        if !seenIDs.insert(item.id).inserted {
            throw ScreenValidationError.duplicateID(item.id)
        }
        if let p = item.padding {
            guard p.count == 4, p.allSatisfy({ $0.isFinite && $0 >= 0 }) else {
                throw ScreenValidationError.invalidPadding(item.id)
            }
        }
        if let limit = item.limit, limit < 0 {
            throw ScreenValidationError.invalidLimit(item.id)
        }
        if item.kind == "text", let value = item.value {
            initial[item.id] = value
        }
        if let children = item.children {
            for child in children {
                try visit(child, depth: depth + 1)
            }
        }
    }

    try visit(root, depth: 0)
    return initial
}

private struct NativeElement: View {
    let item: Element
    @Binding var values: [Int: String]

    private var value: String { values[item.id] ?? item.value ?? "" }
    private var caption: String { item.label ?? "" }

    private var padding: EdgeInsets {
        guard let p = item.padding, p.count == 4 else {
            return EdgeInsets()
        }
        return EdgeInsets(
            top: max(0, p[1].isFinite ? p[1] : 0),
            leading: max(0, p[0].isFinite ? p[0] : 0),
            bottom: max(0, p[3].isFinite ? p[3] : 0),
            trailing: max(0, p[2].isFinite ? p[2] : 0)
        )
    }

    private var safeSpacing: CGFloat? {
        guard let spacing = item.spacing, spacing.isFinite, spacing >= 0 else {
            return nil
        }
        return spacing
    }

    private func update(_ text: String) {
        values[item.id] = text
        if let target = item.target, target > 0 {
            values[target] = (item.prefix ?? "") + text
        }
    }

    private var input: Binding<String> {
        Binding(
            get: { value },
            set: { text in
                if let limit = item.limit, limit >= 0, text.count > limit { return }
                if item.numeric == true {
                    var digits = text
                    if item.signed == true && digits.first == "-" { digits.removeFirst() }
                    if item.decimal == true, let dot = digits.firstIndex(of: ".") {
                        digits.remove(at: dot)
                    }
                    guard digits.allSatisfy({ $0.isNumber }) else { return }
                }
                update(text)
            }
        )
    }

    private var keyboard: UIKeyboardType {
        if item.email == true { return .emailAddress }
        if item.numeric != true { return .default }
        if item.signed == true { return .numbersAndPunctuation }
        return item.decimal == true ? .decimalPad : .numberPad
    }

    @ViewBuilder private var control: some View {
        switch item.kind {
        case "column", "row":
            let stack = item.kind == "row"
                ? AnyLayout(HStackLayout(spacing: safeSpacing))
                : AnyLayout(VStackLayout(alignment: .leading, spacing: safeSpacing))
            stack {
                ForEach(item.children ?? []) { child in
                    NativeElement(item: child, values: $values)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
            }
            .padding(padding)
        case "text":
            let heading = ["headline", "display", "title"].contains(item.role ?? "")
            Text(verbatim: value)
                .font(heading ? .title.bold() : .body)
                .accessibilityAddTraits(heading ? .isHeader : [])
        case "button":
            Button(caption) {
                if let target = item.target, target > 0,
                   let amount = item.amount,
                   let number = Int64(values[target] ?? "") {
                    let result = number.addingReportingOverflow(Int64(amount))
                    if !result.overflow {
                        values[target] = String(result.partialValue)
                    }
                }
            }
            .buttonStyle(.borderedProminent)
        case "switch", "checkbox":
            Toggle(
                caption,
                isOn: Binding(
                    get: { values[item.id].map { $0 == "True" } ?? item.checked ?? false },
                    set: { update($0 ? "True" : "False") }
                )
            )
        case "input":
            VStack(alignment: .leading, spacing: 5) {
                if !caption.isEmpty {
                    Text(caption)
                        .font(.subheadline)
                        .accessibilityHidden(true)
                }
                Group {
                    if item.secure == true {
                        SecureField(item.placeholder ?? "", text: input)
                    } else {
                        TextField(
                            item.placeholder ?? "",
                            text: input,
                            axis: item.multiline == true ? .vertical : .horizontal
                        )
                    }
                }
                .textFieldStyle(.roundedBorder)
                .keyboardType(keyboard)
                .accessibilityLabel(caption.isEmpty ? item.placeholder ?? "" : caption)
                .disabled(item.readonly == true)
            }
        default:
            Text("Unsupported native control")
        }
    }

    var body: some View {
        control.disabled(item.disabled == true)
    }
}

@main
struct YuktaraApp: App {
    private let screen: Screen?
    private let loadError: String?
    @State private var values: [Int: String]

    init() {
        do {
            guard let url = Bundle.main.url(forResource: "screen", withExtension: "json") else {
                throw ScreenValidationError.missingFile
            }
            let data = try Data(contentsOf: url)
            guard data.count <= ScreenLimits.maxJSONBytes else {
                throw ScreenValidationError.fileTooLarge
            }
            guard let document = try? JSONDecoder().decode(Screen.self, from: data) else {
                throw ScreenValidationError.decodeFailed
            }
            let initial = try validateAndCollectInitial(document.root)
            self.screen = document
            self.loadError = nil
            self._values = State(initialValue: initial)
        } catch {
            #if DEBUG
            print("Yuktara screen load failed: \(error.localizedDescription)")
            #endif
            self.screen = nil
            self.loadError = error.localizedDescription
            self._values = State(initialValue: [:])
        }
    }

    var body: some Scene {
        WindowGroup {
            NavigationStack {
                if let screen {
                    ScrollView {
                        NativeElement(item: screen.root, values: $values)
                            .frame(maxWidth: .infinity, alignment: .leading)
                    }
                    .scrollDismissesKeyboard(.interactively)
                    .navigationTitle(screen.title)
                    .navigationBarTitleDisplayMode(.inline)
                } else {
                    VStack(spacing: 8) {
                        Text("Invalid Yuktara Screen")
                            .font(.headline)
                        Text(loadError ?? "Unable to load screen.json.")
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                            .multilineTextAlignment(.center)
                    }
                    .padding()
                }
            }
        }
    }
}
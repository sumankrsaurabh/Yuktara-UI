import SwiftUI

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

private struct NativeElement: View {
    let item: Element
    @Binding var values: [Int: String]

    private var value: String { values[item.id] ?? item.value ?? "" }
    private var caption: String { item.label ?? "" }
    private var padding: EdgeInsets {
        let p = item.padding ?? [0, 0, 0, 0]
        return EdgeInsets(top: p[1], leading: p[0], bottom: p[3], trailing: p[2])
    }

    private func update(_ text: String) {
        values[item.id] = text
        if let target = item.target {
            values[target] = (item.prefix ?? "") + text
        }
    }

    private var input: Binding<String> {
        Binding(get: { value }, set: { text in
            if let limit = item.limit, text.count > limit { return }
            if item.numeric == true {
                var digits = text
                if item.signed == true && digits.first == "-" { digits.removeFirst() }
                if item.decimal == true, let dot = digits.firstIndex(of: ".") {
                    digits.remove(at: dot)
                }
                guard digits.allSatisfy({ $0.isNumber }) else { return }
            }
            update(text)
        })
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
                ? AnyLayout(HStackLayout(spacing: item.spacing))
                : AnyLayout(VStackLayout(alignment: .leading, spacing: item.spacing))
            stack {
                ForEach(item.children ?? []) { child in
                    NativeElement(item: child, values: $values)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
            }.padding(padding)
        case "text":
            let heading = ["headline", "display", "title"].contains(item.role ?? "")
            Text(verbatim: value)
                .font(heading ? .title.bold() : .body)
                .accessibilityAddTraits(heading ? .isHeader : [])
        case "button":
            Button(caption) {
                if let target = item.target, let amount = item.amount,
                   let number = Int(values[target] ?? "") {
                    let result = number.addingReportingOverflow(amount)
                    if !result.overflow { values[target] = String(result.partialValue) }
                }
            }.buttonStyle(.borderedProminent)
        case "switch", "checkbox":
            Toggle(caption, isOn: Binding(
                get: { values[item.id].map { $0 == "True" } ?? item.checked ?? false },
                set: { update($0 ? "True" : "False") }
            ))
        case "input":
            VStack(alignment: .leading, spacing: 5) {
                if !caption.isEmpty { Text(caption).font(.subheadline).accessibilityHidden(true) }
                Group {
                    if item.secure == true {
                        SecureField(item.placeholder ?? "", text: input)
                    } else {
                        TextField(item.placeholder ?? "", text: input,
                                  axis: item.multiline == true ? .vertical : .horizontal)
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
    private let screen: Screen
    @State private var values: [Int: String]

    init() {
        guard let url = Bundle.main.url(forResource: "screen", withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let document = try? JSONDecoder().decode(Screen.self, from: data)
        else { fatalError("Missing or invalid Yuktara screen") }
        screen = document
        var initial = [Int: String]()
        func load(_ item: Element) {
            if item.kind == "text" { initial[item.id] = item.value }
            item.children?.forEach(load)
        }
        load(document.root)
        _values = State(initialValue: initial)
    }

    var body: some Scene {
        WindowGroup {
            NavigationStack {
                ScrollView {
                    NativeElement(item: screen.root, values: $values)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
                .scrollDismissesKeyboard(.interactively)
                .navigationTitle(screen.title)
                .navigationBarTitleDisplayMode(.inline)
            }
        }
    }
}

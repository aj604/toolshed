use courier::delivery::{Delivery, State};

#[test]
fn a_new_delivery_waits() {
    let d = Delivery { id: 1, destination: "a".into(), state: State::Waiting };
    assert_eq!(d.state, State::Waiting);
}

package com.portfolio.payment;

import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Component;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import java.time.Instant;
import java.util.Map;
import java.util.UUID;

@Component
public class PaymentEvents {
    private static final Logger log = LoggerFactory.getLogger(PaymentEvents.class);
    private final KafkaTemplate<String, Object> kafka;
    PaymentEvents(KafkaTemplate<String, Object> kafka) { this.kafka = kafka; }
    void publish(String type, Payment payment) {
        var event = Map.of("id", UUID.randomUUID().toString(), "type", type, "source", "payment-service", "occurredAt", Instant.now().toString(), "data", payment);
        try {
            kafka.send("commerce.domain-events", payment.getId().toString(), event)
                .whenComplete((result, error) -> {
                    if (error != null) log.warn("Could not publish {} for payment {}", type, payment.getId(), error);
                });
        } catch (RuntimeException error) {
            log.warn("Could not publish {} for payment {}", type, payment.getId(), error);
        }
    }
}

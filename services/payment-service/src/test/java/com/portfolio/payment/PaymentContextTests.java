package com.portfolio.payment;

import org.junit.jupiter.api.Test;
import org.apache.kafka.clients.producer.ProducerConfig;
import org.apache.kafka.common.serialization.Serializer;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import static org.junit.jupiter.api.Assertions.assertTrue;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.kafka.core.KafkaTemplate;

import static org.junit.jupiter.api.Assertions.assertNotNull;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.NONE, properties = {
    "spring.datasource.url=jdbc:h2:mem:payment;DB_CLOSE_DELAY=-1",
    "spring.datasource.driver-class-name=org.h2.Driver",
    "spring.jpa.hibernate.ddl-auto=create-drop"
})
class PaymentContextTests {
    @Autowired KafkaTemplate<?, ?> kafka;
    @Autowired PaymentController controller;

    @Test
    @SuppressWarnings("unchecked")
    void configuredSerializerWritesPaymentEvents() throws Exception {
        var config = kafka.getProducerFactory().getConfigurationProperties();
        var configured = config.get(ProducerConfig.VALUE_SERIALIZER_CLASS_CONFIG);
        Class<?> type = configured instanceof Class<?> value
            ? value : Class.forName(configured.toString());
        try (var serializer = (Serializer<Object>) type.getDeclaredConstructor().newInstance()) {
            serializer.configure(config, false);
            var payment = new Payment("order-123", new BigDecimal("129.99"), "GBP",
                "demo-card", Payment.Status.CAPTURED);
            var event = Map.of("type", "payment.captured", "data", payment);
            var json = new String(serializer.serialize("commerce.domain-events", event),
                StandardCharsets.UTF_8);
            assertTrue(json.contains("payment.captured"));
            assertTrue(json.contains("order-123"));
            assertTrue(json.contains("129.99"));
        }
    }

    @Test void startsWithKafkaAutoConfiguration() {
        assertNotNull(kafka);
        assertNotNull(controller);
    }
}

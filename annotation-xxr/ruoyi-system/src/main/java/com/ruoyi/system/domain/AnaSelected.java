/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/21
 * @Time        : 14:46
 * @Description :
 */
package com.ruoyi.system.domain;

import lombok.Data;

@Data
public class AnaSelected {
    Long id;
    Long selectedId;
    String targetTable;
    Long taskId;
}

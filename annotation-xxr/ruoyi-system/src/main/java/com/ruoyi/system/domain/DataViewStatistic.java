/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2024/6/4
 * @Time        : 上午9:44
 * @Description :
 */
package com.ruoyi.system.domain;

import lombok.Data;

@Data
public class DataViewStatistic {
    private Long  datasetNum;
    private Long caseNum;
    private Long labeledNum;
    private Long taskFinishedNum;
    private Long taskNum;
}
